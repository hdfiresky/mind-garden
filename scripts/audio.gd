extends Node
## Pooled SFX plus two looping tracks. Added by main.gd as "Audio".

const SFX := {
	"ui_move": "res://audio/ui_move.wav",
	"ui_confirm": "res://audio/ui_confirm.wav",
	"orb_1": "res://audio/orb_1.wav",
	"orb_2": "res://audio/orb_2.wav",
	"orb_3": "res://audio/orb_3.wav",
	"orb_4": "res://audio/orb_4.wav",
	"flip": "res://audio/flip.wav",
	"match": "res://audio/match.wav",
	"correct": "res://audio/correct.wav",
	"miss": "res://audio/miss.wav",
	"round_start": "res://audio/round_start.wav",
	"round_end": "res://audio/round_end.wav",
	"growth": "res://audio/growth.wav",
	"streak": "res://audio/streak.wav",
	"pause": "res://audio/pause.wav",
}
const MUSIC := {
	"garden": "res://audio/bgm_garden.wav",
	"practice": "res://audio/bgm_practice.wav",
}
const POOL := 12

var muted := false
var _players: Array[AudioStreamPlayer] = []
var _next := 0
var _music: AudioStreamPlayer
var _music_key := ""
var _cache := {}


func _ready() -> void:
	process_mode = Node.PROCESS_MODE_ALWAYS
	add_to_group("audio")
	for i in range(POOL):
		var p := AudioStreamPlayer.new()
		p.bus = "Master"
		p.volume_db = -7.0
		add_child(p)
		_players.append(p)
	_music = AudioStreamPlayer.new()
	_music.bus = "Master"
	_music.volume_db = -13.0
	add_child(_music)


func set_muted(value: bool) -> void:
	muted = value
	AudioServer.set_bus_mute(0, muted)


func play(sound: String, pitch: float = 1.0, volume_db: float = 0.0) -> void:
	if muted or not SFX.has(sound):
		return
	var stream := _stream(SFX[sound], false)
	if stream == null:
		return
	var p := _players[_next]
	_next = (_next + 1) % POOL
	p.stream = stream
	p.pitch_scale = clampf(pitch, 0.5, 2.0)
	p.volume_db = -7.0 + volume_db
	p.play()


func music(key: String) -> void:
	if key == _music_key and _music.playing:
		return
	if not MUSIC.has(key):
		_music.stop()
		_music_key = ""
		return
	var stream := _stream(MUSIC[key], true)
	if stream == null:
		return
	_music_key = key
	_music.stream = stream
	_music.play()


func stop_music() -> void:
	_music.stop()
	_music_key = ""


func _stream(path: String, loop: bool) -> AudioStream:
	if not ResourceLoader.exists(path):
		return null
	if not _cache.has(path):
		_cache[path] = load(path)
	var stream = _cache[path]
	if stream is AudioStreamWAV and loop:
		var wav := stream as AudioStreamWAV
		wav.loop_mode = AudioStreamWAV.LOOP_FORWARD
		wav.loop_begin = 0
		wav.loop_end = int(wav.get_length() * float(wav.mix_rate))
	return stream
