//
//  ShotData.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import Foundation

struct ShotData: Identifiable, Codable, Sendable {
    let id: UUID
    let shotNumber: Int
    let overallScore: Double
    let elbowAngle: Double
    let elbowScore: Double
    let releaseAngle: Double
    let releaseScore: Double
    let followThrough: Double
    let kneeBend: Double
    let balance: Double
    let durationMs: Double
    let feedback: [String]
    let timestamp: Date

    init(
        id: UUID = UUID(),
        shotNumber: Int,
        overallScore: Double,
        elbowAngle: Double,
        elbowScore: Double,
        releaseAngle: Double,
        releaseScore: Double,
        followThrough: Double,
        kneeBend: Double,
        balance: Double,
        durationMs: Double,
        feedback: [String],
        timestamp: Date = Date()
    ) {
        self.id = id
        self.shotNumber = shotNumber
        self.overallScore = overallScore
        self.elbowAngle = elbowAngle
        self.elbowScore = elbowScore
        self.releaseAngle = releaseAngle
        self.releaseScore = releaseScore
        self.followThrough = followThrough
        self.kneeBend = kneeBend
        self.balance = balance
        self.durationMs = durationMs
        self.feedback = feedback
        self.timestamp = timestamp
    }
}

struct SessionStats: Sendable {
    let totalShots: Int
    let averageScore: Double
    let bestScore: Double
    let worstScore: Double
    let duration: TimeInterval

    static let empty = SessionStats(
        totalShots: 0,
        averageScore: 0,
        bestScore: 0,
        worstScore: 0,
        duration: 0
    )
}
