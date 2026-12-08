extends SceneTree
## Audio asset smoke test: every declared SFX/music file imports and music
## streams can be looped. Headless:
##   godot --headless --path . -s tools/audio_test.gd

const AudioScript = preload("res://scripts/audio.gd")

var failures := 0


func check(condition: bool, message: String) -> void:
	if condition:
		print("  ok   ", message)
	else:
		failures += 1
		printerr("  FAIL ", message)


func _initialize() -> void:
	_run.call_deferred()


func _run() -> void:
	print("Mind Garden audio")
	var audio = AudioScript.new()
	get_root().add_child(audio)
	for name in AudioScript.SFX.keys():
		var path: String = AudioScript.SFX[name]
		check(ResourceLoader.exists(path), "%s file exists" % name)
		check(audio._stream(path, false) != null, "%s imports as a stream" % name)
	for name in AudioScript.MUSIC.keys():
		var path: String = AudioScript.MUSIC[name]
		check(ResourceLoader.exists(path), "%s music exists" % name)
		var stream = audio._stream(path, true)
		check(stream != null, "%s imports as a stream" % name)
		if stream is AudioStreamWAV:
			var wav := stream as AudioStreamWAV
			check(wav.loop_mode == AudioStreamWAV.LOOP_FORWARD, "%s loops forward" % name)
			check(wav.loop_end > 0, "%s loop end is set" % name)
			check(wav.get_length() > 30.0, "%s is a full loop" % name)
	print("")
	if failures == 0:
		print("ALL PASS")
	else:
		printerr("%d FAILURE(S)" % failures)
	quit(0 if failures == 0 else 1)
