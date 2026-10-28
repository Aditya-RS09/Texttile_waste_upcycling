// My listings: GET /api/listings/mine. Pull to refresh; loading / empty / error states.

import 'package:flutter/material.dart';

import '../api/models.dart';
import '../app_scope.dart';
import '../theme.dart';
import '../widgets/common.dart';

class ListingsTab extends StatefulWidget {
  const ListingsTab({super.key, required this.onPost});
  final VoidCallback onPost;

  @override
  State<ListingsTab> createState() => ListingsTabState();
}

class ListingsTabState extends State<ListingsTab> {
  Future<List<Listing>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= AppScope.of(context).api.myListings();
  }

  /// Called after posting a new lot, and by pull-to-refresh.
  Future<void> reload() async {
    final next = AppScope.of(context).api.myListings();
    setState(() {
      _future = next;
    });
    try {
      await next;
    } catch (_) {
      /* the FutureBuilder shows the error */
    }
  }

  @override
  Widget build(BuildContext context) {
    final api = AppScope.of(context).api;
    return FutureBuilder<List<Listing>>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const StateView.loading(label: 'Loading your listings');
        }
        if (snap.hasError) {
          return StateView.error(
            message: snap.error.toString(),
            onAction: reload,
          );
        }
        final lots = snap.data!;
        if (lots.isEmpty) {
          return StateView.empty(
            title: 'No lots yet',
            message: 'Take a photo of your leftover fabric and post it in under a minute.',
            actionLabel: 'Post scrap',
            onAction: widget.onPost,
          );
        }
        return RefreshIndicator(
          onRefresh: reload,
          child: ListView.separated(
            padding: const EdgeInsets.fromLTRB(
              16,
              16,
              16,
              96,
            ), // room for the floating button
            itemCount: lots.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (_, i) {
              final lot = lots[i];
              return Card(
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 8,
                  ),
                  leading: LotThumb(
                    url: api.mediaUrl(lot.thumbUrl),
                    swatch: lot.swatch,
                  ),
                  title: Text(
                    lot.title,
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  subtitle: Text(
                    '${formatRupees(lot.pricePerKg)}/kg · ${formatKg(lot.weightKg)} kg · ${lot.code}',
                  ),
                  trailing: StatusChip(lot.status),
                ),
              );
            },
          ),
        );
      },
    );
  }
}
