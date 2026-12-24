class_name CartCollisionHelper
extends RefCounted
## Compound physics collision shapes matching V7 bullock_cart*.glb bounds exactly:
## X=[-1.032, 1.032], Y=[-0.024, 2.024], Z=[-1.400, 3.095] (front draft pole & yoke at +Z, push handle at Z=-1.36).

static func add_cart_colliders(body: PhysicsBody3D) -> void:
	var shapes: Array[Dictionary] = [
		{"name": "Col_Bed", "type": "box", "size": Vector3(1.48, 0.72, 2.74), "pos": Vector3(0.0, 1.06, 0.0), "rot": Vector3.ZERO},
		{"name": "Col_Canopy", "type": "box", "size": Vector3(1.48, 0.76, 1.92), "pos": Vector3(0.0, 1.66, -0.12), "rot": Vector3.ZERO},
		{"name": "Col_WheelL", "type": "cyl", "r": 0.704, "h": 0.22, "pos": Vector3(-0.91, 0.704, -0.15), "rot": Vector3(0.0, 0.0, PI * 0.5)},
		{"name": "Col_WheelR", "type": "cyl", "r": 0.704, "h": 0.22, "pos": Vector3(0.91, 0.704, -0.15), "rot": Vector3(0.0, 0.0, PI * 0.5)},
		{"name": "Col_DraftPole", "type": "box", "size": Vector3(0.28, 0.34, 1.72), "pos": Vector3(0.0, 0.62, 2.20), "rot": Vector3.ZERO},
		{"name": "Col_YokeCrossbeam", "type": "box", "size": Vector3(1.52, 0.28, 0.26), "pos": Vector3(0.0, 0.56, 2.96), "rot": Vector3.ZERO},
	]
	for spec in shapes:
		var cs := CollisionShape3D.new()
		cs.name = str(spec["name"])
		cs.position = spec["pos"] as Vector3
		cs.rotation = spec["rot"] as Vector3
		if spec["type"] == "box":
			var bx := BoxShape3D.new()
			bx.size = spec["size"] as Vector3
			cs.shape = bx
		else:
			var cy := CylinderShape3D.new()
			cy.radius = float(spec["r"])
			cy.height = float(spec["h"])
			cs.shape = cy
		body.add_child(cs)
