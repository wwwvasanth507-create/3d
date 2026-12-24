extends CanvasLayer
## Android touch controls for Ponniyin Perarasan.

var _active := false
var _joy_center := Vector2.ZERO
var _joy_id := -1
var _look_id := -1
var _knob: ColorRect = null

func _ready() -> void:
	layer = 20
	_active = OS.has_feature("android") or OS.has_feature("ios")
	visible = _active
	if _active:
		var base := ColorRect.new()
		base.color = Color(1, 1, 1, 0.16); base.size = Vector2(140, 140)
		base.anchor_top = 1.0; base.anchor_bottom = 1.0; base.position = Vector2(36, -180)
		add_child(base)
		_knob = ColorRect.new()
		_knob.color = Color(1, 0.85, 0.35, 0.65); _knob.size = Vector2(54, 54); _knob.position = Vector2(43, 43)
		base.add_child(_knob)
		_btn("தாக்கு / SLASH", Vector2(-160, -110), func(): GameState.virtual_attack = true)
		_btn("பேசு / READ", Vector2(-160, -178), func(): GameState.virtual_interact = true)
		_btn("தாவு / JUMP", Vector2(-315, -110), func(): GameState.virtual_jump = true)
		_btn("ஓடு / RUN", Vector2(-315, -178), func(): GameState.virtual_sprint = not GameState.virtual_sprint)

func _btn(txt: String, off: Vector2, cb: Callable) -> void:
	var b := Button.new(); b.text = txt
	b.anchor_left = 1.0; b.anchor_right = 1.0; b.anchor_top = 1.0; b.anchor_bottom = 1.0
	b.offset_left = off.x; b.offset_top = off.y; b.offset_right = off.x + 142; b.offset_bottom = off.y + 54
	b.pressed.connect(cb)
	add_child(b)

func _input(event: InputEvent) -> void:
	if not _active: return
	var hx := get_viewport().get_visible_rect().size.x * 0.45
	if event is InputEventScreenTouch:
		if event.pressed:
			if event.position.x < hx and _joy_id == -1: _joy_id = event.index; _joy_center = event.position
			elif event.position.x >= hx and _look_id == -1: _look_id = event.index
		else:
			if event.index == _joy_id: _joy_id = -1; GameState.virtual_move_vec = Vector2.ZERO; _knob.position = Vector2(43, 43)
			elif event.index == _look_id: _look_id = -1
	elif event is InputEventScreenDrag:
		if event.index == _joy_id:
			var d: Vector2 = event.position - _joy_center
			var c: Vector2 = d.limit_length(55.0)
			GameState.virtual_move_vec = c / 55.0
			_knob.position = Vector2(43, 43) + c * 0.75
		elif event.index == _look_id:
			GameState.virtual_look_delta += event.relative
