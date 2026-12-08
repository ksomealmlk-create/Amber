import 'package:audioplayers/audioplayers.dart';
import 'package:shared_preferences/shared_preferences.dart';

/// موسيقى خلفية: مقطع لكل عالم (world01..world11) + مقطع للقوائم (menu)
class Music {
  Music._();
  static final Music I = Music._();

  final AudioPlayer _p = AudioPlayer(playerId: 'amber_music');
  String? _cur;
  bool muted = false;
  bool _paused = false;
  static const _k = 'amber_music_muted';
  static const double _vol = .55;

  static String trackFor(int world) => 'world${world.toString().padLeft(2, '0')}';

  Future<void> init() async {
    try {
      final sp = await SharedPreferences.getInstance();
      muted = sp.getBool(_k) ?? false;
      await _p.setReleaseMode(ReleaseMode.loop);
      await _p.setVolume(_vol);
    } catch (_) {}
  }

  /// يشغّل المقطع ويتجاهل الطلب إن كان هو نفسه شغّال (لا يعيد من البداية بين مراحل نفس العالم)
  Future<void> play(String name) async {
    if (_cur == name) return;
    _cur = name;
    if (muted || _paused) return;
    await _start(name);
  }

  Future<void> _start(String name) async {
    try {
      await _p.stop();
      await _p.play(AssetSource('music/$name.ogg'), volume: _vol);
    } catch (_) {}
  }

  Future<void> playWorld(int world) => play(trackFor(world));
  Future<void> playMenu() => play('menu');

  Future<void> setMuted(bool m) async {
    muted = m;
    try {
      final sp = await SharedPreferences.getInstance();
      await sp.setBool(_k, m);
      if (m) {
        await _p.pause();
      } else if (_cur != null) {
        await _start(_cur!);
      }
    } catch (_) {}
  }

  /// عند خروج التطبيق للخلفية / عودته
  Future<void> appPaused() async {
    _paused = true;
    try { await _p.pause(); } catch (_) {}
  }

  Future<void> appResumed() async {
    _paused = false;
    if (muted || _cur == null) return;
    try { await _p.resume(); } catch (_) { await _start(_cur!); }
  }
}
