//
//  CoachBuddyApp.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import SwiftUI

@main
struct CoachBuddyApp: App {
    @State private var viewModel = SessionViewModel()

    var body: some Scene {
        WindowGroup {
            DashboardView(viewModel: viewModel)
        }
    }
}
