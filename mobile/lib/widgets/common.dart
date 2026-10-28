// Small shared pieces: the loading / empty / error view every list uses
// (ui-ux-brief: never a blank screen), status chips, lot thumbnails and banners.

import 'package:flutter/material.dart';

import '../theme.dart';

class StateView extends StatelessWidget {
  const StateView.loading({super.key, this.label = 'Loading…'})
    : title = null,
      message = null,
      actionLabel = null,
      onAction = null,
      icon = null,
      _error = false;

  const StateView.empty({
    super.key,
    required this.title,
    this.message,
    this.actionLabel,
    this.onAction,
    this.icon = Icons.inventory_2_outlined,
  }) : label = '',
       _error = false;

  const StateView.error({
    super.key,
    required this.message,
    this.onAction,
    this.actionLabel = 'Try again',
  }) : title = "Couldn't load this",
       icon = Icons.error_outline,
       label = '',
       _error = true;

  final String label;
  final String? title;
  final String? message;
  final String? actionLabel;
  final VoidCallback? onAction;
  final IconData? icon;
  final bool _error;

  @override
  Widget build(BuildContext context) {
    if (title == null) {
      return Center(
        child: Semantics(
          label: label,
          child: const CircularProgressIndicator(),
        ),
      );
    }
    return Center(
      child: Padding(
        padding: const EdgeInsets.all(32),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(icon, size: 44, color: _error ? Brand.bad : Brand.muted),
            const SizedBox(height: 12),
            Text(
              title!,
              textAlign: TextAlign.center,
              style: const TextStyle(fontSize: 17, fontWeight: FontWeight.w700),
            ),
            if (message != null) ...[
              const SizedBox(height: 6),
              Text(
                message!,
                textAlign: TextAlign.center,
                style: const TextStyle(color: Brand.muted),
              ),
            ],
            if (onAction != null) ...[
              const SizedBox(height: 16),
              _error
                  ? OutlinedButton(
                      onPressed: onAction,
                      child: Text(actionLabel!),
                    )
                  : FilledButton(
                      onPressed: onAction,
                      child: Text(actionLabel!),
                    ),
            ],
          ],
        ),
      ),
    );
  }
}

class StatusChip extends StatelessWidget {
  const StatusChip(this.status, {super.key});
  final String status;

  @override
  Widget build(BuildContext context) {
    final s = statusStyle(status);
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      decoration: BoxDecoration(
        color: s.bg,
        borderRadius: BorderRadius.circular(999),
        border: Border.all(color: Brand.line),
      ),
      child: Text(
        s.text,
        style: TextStyle(
          color: s.fg,
          fontSize: 12,
          fontWeight: FontWeight.w600,
        ),
      ),
    );
  }
}

/// The lot photo, or its colour swatch when there's no photo (seeded demo lots).
class LotThumb extends StatelessWidget {
  const LotThumb({super.key, this.url, this.swatch, this.size = 56});
  final String? url;
  final String? swatch;
  final double size;

  Color get _swatchColour {
    final hex = swatch?.replaceFirst('#', '');
    final value = hex != null && hex.length == 6
        ? int.tryParse(hex, radix: 16)
        : null;
    return value != null ? Color(0xFF000000 | value) : Brand.line;
  }

  @override
  Widget build(BuildContext context) {
    final placeholder = Container(
      width: size,
      height: size,
      color: _swatchColour,
    );
    return ClipRRect(
      borderRadius: BorderRadius.circular(10),
      child: url == null
          ? placeholder
          : Image.network(
              url!,
              width: size,
              height: size,
              fit: BoxFit.cover,
              errorBuilder: (_, _, _) => placeholder,
              semanticLabel: 'Fabric photo',
            ),
    );
  }
}

class Banner extends StatelessWidget {
  const Banner(this.text, {super.key, this.error = false, this.icon});
  final String text;
  final bool error;
  final IconData? icon;

  @override
  Widget build(BuildContext context) {
    return Semantics(
      liveRegion: true,
      child: Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: error ? Brand.badSoft : Brand.warnSoft,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            Icon(
              icon ?? (error ? Icons.error_outline : Icons.info_outline),
              size: 20,
              color: error ? Brand.bad : Brand.warn,
            ),
            const SizedBox(width: 8),
            Expanded(
              child: Text(text, style: const TextStyle(color: Brand.text)),
            ),
          ],
        ),
      ),
    );
  }
}

/// "28 Oct, 14:05" (local time) for timelines.
String shortDateTime(DateTime t) {
  const months = [
    'Jan',
    'Feb',
    'Mar',
    'Apr',
    'May',
    'Jun',
    'Jul',
    'Aug',
    'Sep',
    'Oct',
    'Nov',
    'Dec',
  ];
  String two(int v) => v.toString().padLeft(2, '0');
  return '${t.day} ${months[t.month - 1]}, ${two(t.hour)}:${two(t.minute)}';
}
