"""WebSocket CV server for CoachBuddy.

Captures video from the camera, runs pose detection, detects shots,
analyzes form, and streams results to connected iOS clients via WebSocket.
"""

import asyncio
import json
import time
import argparse
import cv2
import mediapipe as mp
import websockets
from typing import Any

from cv.utils.pose import PoseSnapshot
from cv.utils.drawing import draw_header, draw_score_badge
from cv.analysis.shot_detector import ShotDetector
from cv.analysis.form_analyzer import analyze_shot
from cv.analysis.trajectory import TrajectoryTracker


class CoachBuddyServer:
    """Main CV processing and WebSocket server."""

    def __init__(self, camera_index: int = 0, port: int = 8765) -> None:
        self._camera_index = camera_index
        self._port = port
        self._clients: set[websockets.WebSocketServerProtocol] = set()
        self._shot_detector = ShotDetector(shooting_hand="right")
        self._trajectory_tracker = TrajectoryTracker()
        self._scores: list[float] = []
        self._running = False

    async def _broadcast(self, message: dict[str, Any]) -> None:
        """Send a JSON message to all connected clients."""
        if not self._clients:
            return
        payload = json.dumps(message)
        disconnected = set()
        for client in self._clients:
            try:
                await client.send(payload)
            except websockets.ConnectionClosed:
                disconnected.add(client)
        self._clients -= disconnected

    async def _handle_client(
        self,
        websocket: websockets.WebSocketServerProtocol,
    ) -> None:
        """Handle a new WebSocket client connection."""
        self._clients.add(websocket)
        print(f"Client connected ({len(self._clients)} total)")

        # Send current state
        await websocket.send(json.dumps({
            "type": "state",
            "shot_count": self._shot_detector.shot_count,
            "avg_score": self._average_score(),
        }))

        try:
            async for message in websocket:
                data = json.loads(message)
                await self._handle_command(data)
        except websockets.ConnectionClosed:
            pass
        finally:
            self._clients.discard(websocket)
            print(f"Client disconnected ({len(self._clients)} total)")

    async def _handle_command(self, data: dict[str, Any]) -> None:
        """Process a command from the iOS app."""
        cmd = data.get("command", "")
        if cmd == "set_hand":
            hand = data.get("hand", "right")
            self._shot_detector = ShotDetector(shooting_hand=hand)
            self._scores.clear()
        elif cmd == "reset":
            self._shot_detector = ShotDetector(
                shooting_hand=self._shot_detector._shooting_hand
            )
            self._scores.clear()
            self._trajectory_tracker.reset()

    def _average_score(self) -> float:
        if not self._scores:
            return 0.0
        return sum(self._scores) / len(self._scores)

    def _process_frame(
        self,
        frame,
        pose_results,
    ) -> dict[str, Any] | None:
        """Process a single frame through the shot detection pipeline.

        Returns a shot result dict if a shot was detected, else None.
        """
        now = time.time()
        snapshot = PoseSnapshot.from_landmarks(
            pose_results.pose_landmarks, timestamp=now
        )

        if snapshot is None:
            return None

        # Track wrist for trajectory
        wrist = (
            snapshot.right_wrist
            if self._shot_detector._shooting_hand == "right"
            else snapshot.left_wrist
        )
        self._trajectory_tracker.add_position(now, wrist)

        # Detect shots
        shot_event = self._shot_detector.update(snapshot)
        if shot_event is None:
            return None

        # Analyze form
        form_score = analyze_shot(shot_event)
        self._scores.append(form_score.overall_score)

        # Estimate trajectory
        trajectory = self._trajectory_tracker.estimate_at_release()
        self._trajectory_tracker.reset()

        result = {
            "type": "shot",
            "shot_number": self._shot_detector.shot_count,
            "overall_score": round(form_score.overall_score, 1),
            "elbow_angle": round(form_score.elbow_angle, 1),
            "elbow_score": round(form_score.elbow_score, 1),
            "release_angle": round(form_score.release_angle, 1),
            "release_score": round(form_score.release_score, 1),
            "follow_through": round(form_score.follow_through_score, 1),
            "knee_bend": round(form_score.knee_bend_score, 1),
            "balance": round(form_score.balance_score, 1),
            "duration_ms": round(shot_event.duration_ms, 0),
            "feedback": list(form_score.feedback),
            "avg_score": round(self._average_score(), 1),
        }

        if trajectory:
            result["launch_angle"] = round(trajectory.launch_angle_deg, 1)
            result["arc_height"] = round(trajectory.estimated_arc_height, 4)

        return result

    async def _run_camera_loop(self) -> None:
        """Main camera capture and processing loop."""
        cap = cv2.VideoCapture(self._camera_index)
        cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
        cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)
        cap.set(cv2.CAP_PROP_FPS, 30)

        mp_pose = mp.solutions.pose
        mp_drawing = mp.solutions.drawing_utils

        with mp_pose.Pose(
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7,
            model_complexity=1,
        ) as pose:
            print("Camera started. Processing frames...")
            self._running = True

            while self._running:
                ret, frame = cap.read()
                if not ret:
                    await asyncio.sleep(0.01)
                    continue

                frame = cv2.flip(frame, 1)
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                rgb.flags.writeable = False
                results = pose.process(rgb)
                rgb.flags.writeable = True

                display = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)

                # Draw pose
                if results.pose_landmarks:
                    mp_drawing.draw_landmarks(
                        display,
                        results.pose_landmarks,
                        mp_pose.POSE_CONNECTIONS,
                    )

                    # Process for shot detection
                    shot_result = self._process_frame(display, results)
                    if shot_result:
                        await self._broadcast(shot_result)

                        # Draw score on frame
                        display = draw_score_badge(
                            display, "Form",
                            shot_result["overall_score"],
                            10, 60,
                        )

                # Draw header HUD
                display = draw_header(
                    display,
                    self._shot_detector.shot_count,
                    self._average_score(),
                    is_recording=bool(self._clients),
                )

                # Broadcast status periodically
                await self._broadcast({
                    "type": "status",
                    "state": self._shot_detector.state,
                    "shot_count": self._shot_detector.shot_count,
                    "avg_score": round(self._average_score(), 1),
                })

                cv2.imshow("CoachBuddy", display)
                if cv2.waitKey(1) & 0xFF in (ord("q"), 27):
                    break

                await asyncio.sleep(0.001)

        cap.release()
        cv2.destroyAllWindows()

    async def start(self) -> None:
        """Start the WebSocket server and camera processing loop."""
        print(f"Starting CoachBuddy server on ws://0.0.0.0:{self._port}")

        server = await websockets.serve(
            self._handle_client, "0.0.0.0", self._port
        )

        await self._run_camera_loop()
        server.close()
        await server.wait_closed()


def main() -> None:
    parser = argparse.ArgumentParser(description="CoachBuddy CV Server")
    parser.add_argument("--port", type=int, default=8765, help="WebSocket port")
    parser.add_argument("--camera", type=int, default=0, help="Camera index")
    args = parser.parse_args()

    server = CoachBuddyServer(camera_index=args.camera, port=args.port)
    asyncio.run(server.start())


if __name__ == "__main__":
    main()
