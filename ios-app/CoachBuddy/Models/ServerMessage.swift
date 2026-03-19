//
//  ServerMessage.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import Foundation

enum ServerMessage: Sendable {
    case shot(ShotData)
    case status(ConnectionStatus)
    case error(String)

    struct ConnectionStatus: Codable, Sendable {
        let state: String
        let shotCount: Int
        let avgScore: Double

        enum CodingKeys: String, CodingKey {
            case state
            case shotCount = "shot_count"
            case avgScore = "avg_score"
        }
    }

    static func parse(from data: Data) -> ServerMessage? {
        guard let json = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
              let type = json["type"] as? String else {
            return nil
        }

        switch type {
        case "shot":
            return parseShotMessage(json)
        case "status":
            if let decoded = try? JSONDecoder().decode(ConnectionStatus.self, from: data) {
                return .status(decoded)
            }
            return nil
        default:
            return nil
        }
    }

    private static func parseShotMessage(_ json: [String: Any]) -> ServerMessage? {
        guard let shotNumber = json["shot_number"] as? Int,
              let overallScore = json["overall_score"] as? Double else {
            return nil
        }

        let shot = ShotData(
            shotNumber: shotNumber,
            overallScore: overallScore,
            elbowAngle: json["elbow_angle"] as? Double ?? 0,
            elbowScore: json["elbow_score"] as? Double ?? 0,
            releaseAngle: json["release_angle"] as? Double ?? 0,
            releaseScore: json["release_score"] as? Double ?? 0,
            followThrough: json["follow_through"] as? Double ?? 0,
            kneeBend: json["knee_bend"] as? Double ?? 0,
            balance: json["balance"] as? Double ?? 0,
            durationMs: json["duration_ms"] as? Double ?? 0,
            feedback: json["feedback"] as? [String] ?? []
        )

        return .shot(shot)
    }
}
