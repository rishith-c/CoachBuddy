//
//  SessionViewModel.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import Foundation

@Observable
final class SessionViewModel {
    private(set) var shots: [ShotData] = []
    private(set) var latestShot: ShotData?
    private(set) var isConnected = false
    private(set) var serverState = "disconnected"
    private(set) var averageScore: Double = 0

    private let webSocket = WebSocketService()
    private var sessionStart: Date?

    var stats: SessionStats {
        guard !shots.isEmpty else { return .empty }
        let scores = shots.map(\.overallScore)
        return SessionStats(
            totalShots: shots.count,
            averageScore: scores.reduce(0, +) / Double(scores.count),
            bestScore: scores.max() ?? 0,
            worstScore: scores.min() ?? 0,
            duration: sessionStart.map { Date().timeIntervalSince($0) } ?? 0
        )
    }

    func connect(serverAddress: String) {
        webSocket.onMessage = { [weak self] message in
            self?.handleMessage(message)
        }
        webSocket.connect(to: serverAddress)
        sessionStart = Date()
        isConnected = true
    }

    func disconnect() {
        webSocket.disconnect()
        isConnected = false
        serverState = "disconnected"
    }

    func setShootingHand(_ hand: String) {
        webSocket.send(command: "set_hand", params: ["hand": hand])
    }

    func resetSession() {
        shots = []
        latestShot = nil
        averageScore = 0
        sessionStart = Date()
        webSocket.send(command: "reset")
    }

    private func handleMessage(_ message: ServerMessage) {
        switch message {
        case .shot(let shotData):
            shots.append(shotData)
            latestShot = shotData
            recalculateAverage()

        case .status(let status):
            serverState = status.state
            averageScore = status.avgScore

        case .error(let errorMessage):
            print("Server error: \(errorMessage)")
        }
    }

    private func recalculateAverage() {
        guard !shots.isEmpty else {
            averageScore = 0
            return
        }
        averageScore = shots.map(\.overallScore).reduce(0, +) / Double(shots.count)
    }
}
