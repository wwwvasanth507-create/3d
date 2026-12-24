extends CanvasLayer
## Android / touch virtual controls: movement joystick, look drag zone, sprint, jump, interact, pause.

var _active: bool = false
var _joy_center := Vector2.ZERO
var _joy_touch_id: int = -1
var _look_touch_id: int = -1
var _joy_knob: ColorRect = null
var _joy_base: ColorRect = null

func _ready() -> void:
	layer = 20
	_active = OS.has_feature("android") or OS.has_feature("ios") or GameState.touch_mode_override
	visible = _active
	if _active:
		_build_controls()

func _build_controls() -> void:
	# Virtual joystick base (bottom-left)
	_joy_base = ColorRect.new()
	_joy_base.color = Color(1, 1, 1, 0.16)
	_joy_base.size = Vector2(140, 140)
	_joy_base.anchor_top = 1.0
	_joy_base.anchor_bottom = 1.0
	_joy_base.position = Vector2(40, -180)
	add_child(_joy_base)

	_joy_knob = ColorRect.new()
	_joy_knob.color = Color(1, 1, 1, 0.52)
	_joy_knob.size = Vector2(54, 54)
	_joy_knob.position = Vector2(43, 43)
	_joy_base.add_child(_joy_knob)

	_make_btn("JUMP / BRAKE", Vector2(-155, -110), Vector2(130, 56), func(): GameState.virtual_jump_pressed = true)
	_make_btn("RIDE / SPEAK", Vector2(-155, -180), Vector2(130, 56), func(): GameState.virtual_interact_pressed = true)
	_make_btn("SPRINT", Vector2(-295, -110), Vector2(120, 56), func(): GameState.virtual_sprint = not GameState.virtual_sprint)
	_make_btn("TN MAP", Vector2(-295, -180), Vector2(120, 56), func(): GameState.toggle_map())

func _make_btn(label_text: String, offset: Vector2, sz: Vector2, on_press: Callable) -> void:
	var b := Button.new()
	b.text = label_text
	b.anchor_left = 1.0
	b.anchor_right = 1.0
	b.anchor_top = 1.0
	b.anchor_bottom = 1.0
	b.offset_left = offset.x
	b.offset_top = offset.y
	b.offset_right = offset.x + sz.x
	b.offset_bottom = offset.y + sz.y
	b.pressed.connect(on_press)
	add_child(b)

func _input(event: InputEvent) -> void:
	if not _active:
		return
	var half_x := get_viewport().get_visible_rect().size.x * 0.45
	if event is InputEventScreenTouch:
		if event.pressed:
			if event.position.x < half_x and _joy_touch_id == -1:
				_joy_touch_id = event.index
				_joy_center = event.position
			elif event.position.x >= half_x and _look_touch_id == -1:
				_look_touch_id = event.index
		else:
			if event.index == _joy_touch_id:
				_joy_touch_id = -1
				GameState.virtual_move_vec = Vector2.ZERO
				if _joy_knob:
					_joy_knob.position = Vector2(43, 43)
			elif event.index == _look_touch_id:
				_look_touch_id = -1
	elif event is InputEventScreenDrag:
		if event.index == _joy_touch_id:
			var delta: Vector2 = (event.position - _joy_center)
			var clamped: Vector2 = delta.limit_length(55.0)
			GameState.virtual_move_vec = clamped / 55.0
			if _joy_knob:
				_joy_knob.position = Vector2(43, 43) + clamped * 0.75
		elif event.index == _look_touch_id:
			GameState.virtual_look_delta += event.relative
