import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:webview_flutter/webview_flutter.dart';
import 'package:webview_flutter_android/webview_flutter_android.dart';

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await SystemChrome.setPreferredOrientations([DeviceOrientation.portraitUp]);
  // Edge-to-edge: UI web memanjang sampai ke belakang status bar dan
  // tombol navigasi, warnanya mengikuti tema yang dipilih di aplikasi.
  await SystemChrome.setEnabledSystemUIMode(SystemUiMode.edgeToEdge);
  SystemChrome.setSystemUIOverlayStyle(
    const SystemUiOverlayStyle(
      statusBarColor: Colors.transparent,
      statusBarIconBrightness: Brightness.light,
      systemNavigationBarColor: Colors.transparent,
      systemNavigationBarDividerColor: Colors.transparent,
      systemNavigationBarIconBrightness: Brightness.light,
    ),
  );
  runApp(const NetCloudMusicApp());
}

class NetCloudMusicApp extends StatelessWidget {
  const NetCloudMusicApp({super.key});

  @override
  Widget build(BuildContext context) {
    return MaterialApp(
      title: 'NetCloud Music',
      debugShowCheckedModeBanner: false,
      theme: ThemeData(
        scaffoldBackgroundColor: const Color(0xFF070B14),
        colorScheme: ColorScheme.fromSeed(
          seedColor: const Color(0xFF00A4DC),
          brightness: Brightness.dark,
        ),
      ),
      home: const PlayerPage(),
    );
  }
}

class PlayerPage extends StatefulWidget {
  const PlayerPage({super.key});

  @override
  State<PlayerPage> createState() => _PlayerPageState();
}

class _PlayerPageState extends State<PlayerPage> {
  late final WebViewController _controller;
  bool _loading = true;
  Color _bgColor = const Color(0xFF070B14);
  double _lastTopInset = -1;
  double _lastBottomInset = -1;

  static Color? _parseHex(Object? value) {
    if (value is! String) return null;
    var hex = value.trim().replaceFirst('#', '');
    if (hex.length == 6) hex = 'FF$hex';
    if (hex.length != 8) return null;
    final parsed = int.tryParse(hex, radix: 16);
    return parsed == null ? null : Color(parsed);
  }

  void _onThemeMessage(JavaScriptMessage message) {
    try {
      final data = jsonDecode(message.message) as Map<String, dynamic>;
      final bg = _parseHex(data['bg']) ?? _bgColor;
      final panel = _parseHex(data['panel']) ?? bg;
      final dark = data['dark'] == true;
      final iconBrightness = dark ? Brightness.light : Brightness.dark;
      SystemChrome.setSystemUIOverlayStyle(
        SystemUiOverlayStyle(
          statusBarColor: Colors.transparent,
          statusBarIconBrightness: iconBrightness,
          systemNavigationBarColor: Colors.transparent,
          systemNavigationBarDividerColor: Colors.transparent,
          systemNavigationBarIconBrightness: iconBrightness,
        ),
      );
      _controller.setBackgroundColor(bg);
      if (mounted && bg != _bgColor) setState(() => _bgColor = bg);
      // panel dipakai sebagai warna dasar dock di sisi web; di sini cukup
      // disimpan lewat latar agar tidak ada kedipan kontras.
      debugPrint('NetCloud theme bg=$bg panel=$panel dark=$dark');
    } catch (_) {
      // Pesan tema tidak valid: abaikan.
    }
  }

  void _pushInsets(double top, double bottom) {
    if (top == _lastTopInset && bottom == _lastBottomInset) return;
    _lastTopInset = top;
    _lastBottomInset = bottom;
    _controller.runJavaScript(
      "document.documentElement.style.setProperty('--top-inset','${top}px');"
      "document.documentElement.style.setProperty('--bottom-padding','${bottom}px');",
    );
  }

  @override
  void initState() {
    super.initState();
    _controller = WebViewController()
      ..setJavaScriptMode(JavaScriptMode.unrestricted)
      ..setBackgroundColor(_bgColor)
      ..addJavaScriptChannel(
        'NetCloudNative',
        onMessageReceived: _onThemeMessage,
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onPageFinished: (_) async {
            if (mounted) setState(() => _loading = false);
            // Kirim ulang tema + inset setelah halaman siap.
            _lastTopInset = -1;
            _lastBottomInset = -1;
            if (mounted) {
              final padding = MediaQuery.viewPaddingOf(context);
              _pushInsets(padding.top, padding.bottom);
            }
            try {
              await _controller.runJavaScript(
                "if(typeof applyTheme==='function'&&typeof state!=='undefined')"
                "applyTheme(state.theme);",
              );
            } catch (_) {}
          },
        ),
      )
      ..loadFlutterAsset('assets/web/index.html');

    final platform = _controller.platform;
    if (platform is AndroidWebViewController) {
      platform.setMediaPlaybackRequiresUserGesture(false);
    }
  }

  Future<void> _onBack() async {
    // Tutup sheet / kembali lewat tombol back bawaan UI NetCloud bila ada.
    try {
      final res = await _controller.runJavaScriptReturningResult(
        "(function(){"
        "var b=document.querySelector('.sheet-backdrop:not(.hidden)');"
        "if(b){b.click();return true;}"
        "var back=document.querySelector('.backbtn');"
        "if(back){back.click();return true;}"
        "return false;})();",
      );
      if (res.toString() == 'true') return;
    } catch (_) {
      // Abaikan, lanjut keluar aplikasi.
    }
    await SystemNavigator.pop();
  }

  @override
  Widget build(BuildContext context) {
    // Inset sistem (status bar + tombol/gesture bar) diteruskan ke CSS
    // supaya menu bawah tepat mepet di atas UI ponsel, tidak dobel.
    final padding = MediaQuery.viewPaddingOf(context);
    WidgetsBinding.instance.addPostFrameCallback((_) {
      _pushInsets(padding.top, padding.bottom);
    });
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) _onBack();
      },
      child: Scaffold(
        backgroundColor: _bgColor,
        body: Stack(
          children: [
            Positioned.fill(child: WebViewWidget(controller: _controller)),
            if (_loading)
              const Center(
                child: CircularProgressIndicator(color: Color(0xFF00A4DC)),
              ),
          ],
        ),
      ),
    );
  }
}
