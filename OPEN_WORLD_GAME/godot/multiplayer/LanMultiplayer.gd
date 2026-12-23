extends Node
## Phase 7 LAN multiplayer foundation using free built-in Godot ENetMultiplayerPeer.
## Disabled by default in single-player; ready for local Wi-Fi / LAN testing.

const DEFAULT_PORT := 24565
const MAX_CLIENTS := 8

signal status_changed(text: String)

var peer: ENetMultiplayerPeer = null

func host_lan(port: int = DEFAULT_PORT) -> Error:
	peer = ENetMultiplayerPeer.new()
	var err := peer.create_server(port, MAX_CLIENTS)
	if err == OK:
		multiplayer.multiplayer_peer = peer
		status_changed.emit("Hosting LAN on port %d" % port)
	else:
		status_changed.emit("Host failed: %s" % error_string(err))
	return err

func join_lan(address: String, port: int = DEFAULT_PORT) -> Error:
	peer = ENetMultiplayerPeer.new()
	var err := peer.create_client(address, port)
	if err == OK:
		multiplayer.multiplayer_peer = peer
		status_changed.emit("Connecting to %s:%d..." % [address, port])
	else:
		status_changed.emit("Join failed: %s" % error_string(err))
	return err

func disconnect_lan() -> void:
	if multiplayer.multiplayer_peer:
		multiplayer.multiplayer_peer.close()
		multiplayer.multiplayer_peer = null
	peer = null
	status_changed.emit("Disconnected")
