import 'dart:async';

import 'package:flutter/foundation.dart';

import '../../core/api/models.dart';
import '../../core/api/tv_api.dart';
import '../../core/storage/credential_store.dart';
import '../../core/discovery/tv_discovery.dart';

enum PairPhase { choose, pin, paired, saved }

class PairingController extends ChangeNotifier {
  PairingController({
    required this.api,
    required this.store,
    required this.discovery,
  });
  final TvApi api;
  final CredentialStore store;
  final TvDiscovery discovery;
  PairPhase phase = PairPhase.choose;
  bool busy = false, scanning = false, _disposed = false;
  int _epoch = 0;
  AppFailure? error;
  List<TvCandidate> candidates = [];
  PairCredential? credential;
  TvEndpoint? endpoint;
  String? certificate;
  TvInfo? info;
  void _emit() {
    if (!_disposed) notifyListeners();
  }

  Future<void> initialise() async {
    busy = true;
    _emit();
    try {
      credential = await store.load();
      if (credential != null) phase = PairPhase.saved;
    } on AppFailure catch (failure) {
      error = failure;
    } finally {
      busy = false;
      _emit();
    }
  }

  Future<void> discover() async {
    if (scanning || busy) return;
    final epoch = ++_epoch;
    error = null;
    scanning = true;
    candidates = [];
    _emit();
    try {
      await discovery.scan((values) {
        if (epoch == _epoch) {
          candidates = values;
          _emit();
        }
      });
    } on AppFailure catch (failure) {
      if (epoch == _epoch) error = failure;
    } finally {
      if (epoch == _epoch) {
        scanning = false;
        _emit();
      }
    }
  }

  /// Returns the certificate at [address], or null after showing why not.
  Future<String?> readCertificate(String address) async {
    if (busy) return null;
    busy = true;
    error = null;
    _emit();
    try {
      await pauseDiscovery();
      return await api.certificateOf(TvEndpoint.parse(address));
    } catch (failure) {
      error = networkFailure(failure);
      return null;
    } finally {
      busy = false;
      _emit();
    }
  }

  /// The router may give the TV a new address. The saved certificate proves
  /// identity, so the key is only ever reused with the same TV.
  Future<void> locate() async {
    final saved = credential;
    if (saved == null || busy) return;
    busy = true;
    error = null;
    _emit();
    try {
      if (await _sameTv(saved, saved.endpoint)) return;
      final found = Completer<TvEndpoint?>();
      final tried = <String>{saved.endpoint.toString()};
      final probes = <Future<void>>[];
      unawaited(() async {
        try {
          await discovery.scan((values) {
            for (final tv in values) {
              if (!tried.add(tv.endpoint.toString())) continue;
              probes.add(
                _sameTv(saved, tv.endpoint).then((same) {
                  if (same && !found.isCompleted) found.complete(tv.endpoint);
                }),
              );
            }
          });
          await Future.wait(probes);
        } catch (_) {
          // The remote screen explains that the TV cannot be reached.
        } finally {
          if (!found.isCompleted) found.complete(null);
        }
      }());
      final endpoint = await found.future;
      await discovery.stop();
      if (endpoint == null || _disposed) return;
      final moved = PairCredential(
        endpoint: endpoint,
        pinHash: saved.pinHash,
        installationId: saved.installationId,
        deviceId: saved.deviceId,
        token: saved.token,
      );
      await store.save(moved);
      credential = moved;
    } on AppFailure catch (failure) {
      error = failure;
    } finally {
      busy = false;
      _emit();
    }
  }

  Future<bool> _sameTv(PairCredential saved, TvEndpoint target) async {
    try {
      final value = await api.info(target, saved.pinHash);
      return value.installationId == saved.installationId;
    } catch (_) {
      return false;
    }
  }

  Future<void> checkTv(String address, String hash) async {
    if (busy) return;
    busy = true;
    error = null;
    _emit();
    try {
      await pauseDiscovery();
      final target = TvEndpoint.parse(address), pin = fingerprint(hash);
      final value = await api.info(target, pin);
      endpoint = target;
      certificate = pin;
      info = value;
      if (!value.pairingOpen) {
        throw const AppFailure(
          'window',
          'On TV, open Family TV settings → Pair a phone, then check the TV again.',
        );
      }
      phase = PairPhase.pin;
    } catch (failure) {
      error = networkFailure(failure);
    } finally {
      busy = false;
      _emit();
    }
  }

  Future<void> pair(String pin, String name) async {
    if (busy || endpoint == null || info == null || certificate == null) return;
    busy = true;
    error = null;
    _emit();
    try {
      final value = await api.pair(endpoint!, certificate!, info!, pin, name);
      await store.save(value);
      credential = value;
      phase = PairPhase.paired;
      info = null;
    } catch (failure) {
      error = networkFailure(failure);
    } finally {
      busy = false;
      _emit();
    }
  }

  Future<void> forget() async {
    if (busy) return;
    busy = true;
    error = null;
    _emit();
    try {
      await store.forget();
      credential = null;
      phase = PairPhase.choose;
      info = null;
    } on AppFailure catch (failure) {
      error = failure;
    } finally {
      busy = false;
      _emit();
    }
  }

  Future<void> pauseDiscovery() async {
    _epoch++;
    scanning = false;
    await discovery.stop();
    _emit();
  }

  void changeTv() {
    if (!busy) {
      phase = PairPhase.choose;
      error = null;
      info = null;
      _emit();
    }
  }

  @override
  void dispose() {
    _disposed = true;
    _epoch++;
    discovery.stop();
    super.dispose();
  }
}
