//
//  SettingsView.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import SwiftUI

struct SettingsView: View {
    @Bindable var viewModel: SessionViewModel
    @Environment(\.dismiss) private var dismiss
    @State private var shootingHand = "right"

    var body: some View {
        NavigationStack {
            Form {
                Section("Shooting Hand") {
                    Picker("Hand", selection: $shootingHand) {
                        Text("Right").tag("right")
                        Text("Left").tag("left")
                    }
                    .pickerStyle(.segmented)
                    .onChange(of: shootingHand) { _, newValue in
                        viewModel.setShootingHand(newValue)
                    }
                }

                Section("Session") {
                    LabeledContent("Total Shots", value: "\(viewModel.stats.totalShots)")
                    LabeledContent("Average Score", value: String(format: "%.1f%%", viewModel.stats.averageScore))
                    LabeledContent("Best Shot", value: String(format: "%.1f%%", viewModel.stats.bestScore))

                    Button("Reset Session", role: .destructive) {
                        viewModel.resetSession()
                    }
                }

                Section("About") {
                    LabeledContent("Version", value: "1.0.0")
                    LabeledContent("Built by", value: "Rishith Chennupati")
                }
            }
            .navigationTitle("Settings")
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    Button("Done") { dismiss() }
                }
            }
        }
    }
}
