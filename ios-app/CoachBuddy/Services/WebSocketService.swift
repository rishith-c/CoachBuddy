//
//  WebSocketService.swift
//  CoachBuddy
//
//  Created by Rishith Chennupati on 3/19/26.
//

import Foundation

@Observable
final class WebSocketService: @unchecked Sendable {
    enum ConnectionState: Sendable {
        case disconnected
        case connecting
        case connected
    }

    private(set) var state: ConnectionState = .disconnected
    private var webSocketTask: URLSessionWebSocketTask?
    private let session = URLSession(configuration: .default)

    var onMessage: ((ServerMessage) -> Void)?

    func connect(to urlString: String) {
        guard let url = URL(string: "ws://\(urlString)") else { return }

        state = .connecting
        webSocketTask = session.webSocketTask(with: url)
        webSocketTask?.resume()
        state = .connected
        listenForMessages()
    }

    func disconnect() {
        webSocketTask?.cancel(with: .normalClosure, reason: nil)
        webSocketTask = nil
        state = .disconnected
    }

    func send(command: String, params: [String: Any] = [:]) {
        var message = params
        message["command"] = command

        guard let data = try? JSONSerialization.data(withJSONObject: message),
              let text = String(data: data, encoding: .utf8) else { return }

        webSocketTask?.send(.string(text)) { error in
            if let error {
                print("WebSocket send error: \(error.localizedDescription)")
            }
        }
    }

    private func listenForMessages() {
        webSocketTask?.receive { [weak self] result in
            switch result {
            case .success(let message):
                switch message {
                case .string(let text):
                    if let data = text.data(using: .utf8),
                       let parsed = ServerMessage.parse(from: data) {
                        DispatchQueue.main.async {
                            self?.onMessage?(parsed)
                        }
                    }
                case .data(let data):
                    if let parsed = ServerMessage.parse(from: data) {
                        DispatchQueue.main.async {
                            self?.onMessage?(parsed)
                        }
                    }
                @unknown default:
                    break
                }
                self?.listenForMessages()

            case .failure:
                DispatchQueue.main.async {
                    self?.state = .disconnected
                }
            }
        }
    }
}
