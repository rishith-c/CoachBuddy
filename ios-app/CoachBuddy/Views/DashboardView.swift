//
//  DashboardView.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import SwiftUI

struct DashboardView: View {
    @Bindable var viewModel: SessionViewModel
    @State private var serverAddress = ""
    @State private var showingSettings = false

    var body: some View {
        NavigationStack {
            ScrollView {
                VStack(spacing: 20) {
                    connectionCard
                    if viewModel.isConnected {
                        scoreCard
                        if let shot = viewModel.latestShot {
                            latestShotCard(shot)
                            feedbackCard(shot)
                        }
                        shotHistoryCard
                    }
                }
                .padding()
            }
            .navigationTitle("CoachBuddy")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button(action: { showingSettings = true }) {
                        Image(systemName: "gearshape")
                    }
                }
            }
            .sheet(isPresented: $showingSettings) {
                SettingsView(viewModel: viewModel)
            }
        }
    }

    private var connectionCard: some View {
        VStack(spacing: 12) {
            HStack {
                Circle()
                    .fill(viewModel.isConnected ? .green : .red)
                    .frame(width: 10, height: 10)
                Text(viewModel.isConnected ? "Connected" : "Disconnected")
                    .font(.subheadline)
                    .foregroundStyle(.secondary)
                Spacer()
            }

            if !viewModel.isConnected {
                HStack {
                    TextField("Server IP:Port", text: $serverAddress)
                        .textFieldStyle(.roundedBorder)
                        .keyboardType(.numbersAndPunctuation)
                        .autocorrectionDisabled()

                    Button("Connect") {
                        viewModel.connect(serverAddress: serverAddress)
                    }
                    .buttonStyle(.borderedProminent)
                    .disabled(serverAddress.isEmpty)
                }
            } else {
                Button("Disconnect", role: .destructive) {
                    viewModel.disconnect()
                }
                .buttonStyle(.bordered)
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private var scoreCard: some View {
        VStack(spacing: 8) {
            Text("Session Score")
                .font(.subheadline)
                .foregroundStyle(.secondary)

            Text("\(viewModel.averageScore, specifier: "%.0f")%")
                .font(.system(size: 64, weight: .bold, design: .rounded))
                .foregroundStyle(scoreColor(viewModel.averageScore))

            HStack(spacing: 24) {
                statItem("Shots", value: "\(viewModel.shots.count)")
                statItem("Best", value: "\(viewModel.stats.bestScore, specifier: "%.0f")%")
                statItem("Worst", value: "\(viewModel.stats.worstScore, specifier: "%.0f")%")
            }
        }
        .padding()
        .frame(maxWidth: .infinity)
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private func latestShotCard(_ shot: ShotData) -> some View {
        VStack(alignment: .leading, spacing: 12) {
            Text("Shot #\(shot.shotNumber)")
                .font(.headline)

            LazyVGrid(columns: [
                GridItem(.flexible()),
                GridItem(.flexible()),
            ], spacing: 12) {
                metricRow("Elbow", angle: shot.elbowAngle, score: shot.elbowScore)
                metricRow("Release", angle: shot.releaseAngle, score: shot.releaseScore)
                metricRow("Follow-Through", angle: 0, score: shot.followThrough)
                metricRow("Knee Bend", angle: 0, score: shot.kneeBend)
                metricRow("Balance", angle: 0, score: shot.balance)
            }
        }
        .padding()
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private func feedbackCard(_ shot: ShotData) -> some View {
        VStack(alignment: .leading, spacing: 8) {
            Label("Coaching Tips", systemImage: "lightbulb.fill")
                .font(.headline)
                .foregroundStyle(.yellow)

            ForEach(shot.feedback, id: \.self) { tip in
                HStack(alignment: .top) {
                    Image(systemName: "arrow.right.circle.fill")
                        .foregroundStyle(.yellow)
                        .font(.caption)
                        .padding(.top, 2)
                    Text(tip)
                        .font(.subheadline)
                }
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private var shotHistoryCard: some View {
        VStack(alignment: .leading, spacing: 8) {
            Text("Shot History")
                .font(.headline)

            if viewModel.shots.isEmpty {
                Text("No shots recorded yet")
                    .foregroundStyle(.secondary)
                    .frame(maxWidth: .infinity, alignment: .center)
                    .padding()
            } else {
                ForEach(viewModel.shots.suffix(10).reversed()) { shot in
                    HStack {
                        Text("#\(shot.shotNumber)")
                            .font(.caption)
                            .foregroundStyle(.secondary)
                            .frame(width: 30)

                        ProgressView(value: shot.overallScore, total: 100)
                            .tint(scoreColor(shot.overallScore))

                        Text("\(shot.overallScore, specifier: "%.0f")%")
                            .font(.caption.monospacedDigit())
                            .frame(width: 40)
                    }
                }
            }
        }
        .padding()
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(.ultraThinMaterial)
        .clipShape(RoundedRectangle(cornerRadius: 16))
    }

    private func metricRow(_ label: String, angle: Double, score: Double) -> some View {
        VStack(spacing: 4) {
            Text(label)
                .font(.caption)
                .foregroundStyle(.secondary)
            Text("\(score, specifier: "%.0f")%")
                .font(.title3.bold())
                .foregroundStyle(scoreColor(score))
            if angle > 0 {
                Text("\(angle, specifier: "%.0f")")
                    .font(.caption2)
                    .foregroundStyle(.secondary)
            }
        }
        .padding(8)
        .frame(maxWidth: .infinity)
        .background(scoreColor(score).opacity(0.1))
        .clipShape(RoundedRectangle(cornerRadius: 8))
    }

    private func statItem(_ label: String, value: String) -> some View {
        VStack(spacing: 2) {
            Text(value)
                .font(.headline.monospacedDigit())
            Text(label)
                .font(.caption)
                .foregroundStyle(.secondary)
        }
    }

    private func scoreColor(_ score: Double) -> Color {
        if score >= 80 { return .green }
        if score >= 60 { return .yellow }
        return .red
    }
}
