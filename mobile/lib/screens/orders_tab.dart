// My orders: GET /api/orders (the API returns only this seller's orders). Tap for details.

import 'package:flutter/material.dart';

import '../api/models.dart';
import '../app_scope.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'order_detail_screen.dart';

class OrdersTab extends StatefulWidget {
  const OrdersTab({super.key});

  @override
  State<OrdersTab> createState() => _OrdersTabState();
}

class _OrdersTabState extends State<OrdersTab> {
  Future<List<Order>>? _future;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= AppScope.of(context).api.myOrders();
  }

  Future<void> _reload() async {
    final next = AppScope.of(context).api.myOrders();
    setState(() {
      _future = next;
    });
    try {
      await next;
    } catch (_) {
      /* shown by the FutureBuilder */
    }
  }

  Future<void> _open(Order order) async {
    await Navigator.of(context).push(
      MaterialPageRoute(builder: (_) => OrderDetailScreen(orderId: order.id)),
    );
    _reload(); // the status may have changed on the detail screen
  }

  @override
  Widget build(BuildContext context) {
    final api = AppScope.of(context).api;
    return FutureBuilder<List<Order>>(
      future: _future,
      builder: (context, snap) {
        if (snap.connectionState != ConnectionState.done) {
          return const StateView.loading(label: 'Loading your orders');
        }
        if (snap.hasError) {
          return StateView.error(
            message: snap.error.toString(),
            onAction: _reload,
          );
        }
        final orders = snap.data!;
        if (orders.isEmpty) {
          return const StateView.empty(
            title: 'No orders yet',
            message:
                'When a buyer pays for one of your lots, it shows up here.',
            icon: Icons.receipt_long_outlined,
          );
        }
        return RefreshIndicator(
          onRefresh: _reload,
          child: ListView.separated(
            padding: const EdgeInsets.all(16),
            itemCount: orders.length,
            separatorBuilder: (_, _) => const SizedBox(height: 10),
            itemBuilder: (_, i) {
              final o = orders[i];
              return Card(
                child: ListTile(
                  contentPadding: const EdgeInsets.symmetric(
                    horizontal: 12,
                    vertical: 8,
                  ),
                  leading: LotThumb(
                    url: api.mediaUrl(o.thumbUrl),
                    swatch: o.swatch,
                  ),
                  title: Text(
                    '${o.code} · ${o.listingTitle}',
                    style: const TextStyle(fontWeight: FontWeight.w600),
                  ),
                  subtitle: Text(
                    '${o.buyerName} · ${o.buyerCity}\nYour payout ${formatRupees(o.payout)}',
                  ),
                  isThreeLine: true,
                  trailing: StatusChip(o.status),
                  onTap: () => _open(o),
                ),
              );
            },
          ),
        );
      },
    );
  }
}
