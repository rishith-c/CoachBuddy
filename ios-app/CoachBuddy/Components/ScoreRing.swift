//
//  ScoreRing.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import SwiftUI

struct ScoreRing: View {
    let score: Double
    let label: String
    var size: CGFloat = 80
    var lineWidth: CGFloat = 8

    private var progress: Double {
        min(score / 100.0, 1.0)
    }

    private var color: Color {
        if score >= 80 { return .green }
        if score >= 60 { return .yellow }
        return .red
    }

    var body: some View {
        VStack(spacing: 4) {
            ZStack {
                Circle()
                    .stroke(color.opacity(0.2), lineWidth: lineWidth)

                Circle()
                    .trim(from: 0, to: progress)
                    .stroke(color, style: StrokeStyle(lineWidth: lineWidth, lineCap: .round))
                    .rotationEffect(.degrees(-90))

                Text("\(score, specifier: "%.0f")")
                    .font(.system(size: size * 0.25, weight: .bold, design: .rounded))
            }
            .frame(width: size, height: size)

            Text(label)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }
}

#Preview {
    HStack(spacing: 20) {
        ScoreRing(score: 92, label: "Elbow")
        ScoreRing(score: 67, label: "Release")
        ScoreRing(score: 45, label: "Balance")
    }
    .padding()
}
