// One order: money, buyer, timeline, and "Mark picked up".
//
// The button only appears when the API lists "picked_up" in this seller's
// allowedActions (services/order_rules.py on the backend), so it never fails.
// The buyer's phone arrives from the API only after payment (contact reveal).

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import '../app_scope.dart';
import '../theme.dart';
import '../widgets/common.dart';

class OrderDetailScreen extends StatefulWidget {
  const OrderDetailScreen({super.key, required this.orderId});
  final int orderId;

  @override
  State<OrderDetailScreen> createState() => _OrderDetailScreenState();
}

class _OrderDetailScreenState extends State<OrderDetailScreen> {
  Future<Order>? _future;
  bool _busy = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    _future ??= AppScope.of(context).api.order(widget.orderId);
  }

  void _reload() => setState(() {
    _future = AppScope.of(context).api.order(widget.orderId);
  });

  Future<void> _markPickedUp(Order order) async {
    final api = AppScope.of(context).api;
    final messenger = ScaffoldMessenger.of(context);
    final ok = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Mark as picked up?'),
        content: Text(
          'Confirm the delivery partner has collected ${order.code} from your unit.',
        ),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Not yet'),
          ),
          FilledButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Yes, picked up'),
          ),
        ],
      ),
    );
    if (ok != true) return;
    setState(() => _busy = true);
    try {
      final updated = await api.markPickedUp(order.id);
      setState(() {
        _future = Future.value(updated);
      });
      messenger.showSnackBar(
        const SnackBar(
          content: Text('Marked picked up. The buyer has been told.'),
        ),
      );
    } on ApiException catch (e) {
      messenger.showSnackBar(SnackBar(content: Text(e.message)));
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Order')),
      body: FutureBuilder<Order>(
        future: _future,
        builder: (context, snap) {
          if (snap.connectionState != ConnectionState.done) {
            return const StateView.loading(label: 'Loading order');
          }
          if (snap.hasError) {
            return StateView.error(
              message: snap.error.toString(),
              onAction: _reload,
            );
          }
          final o = snap.data!;
          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        children: [
                          Expanded(
                            child: Text(
                              o.code,
                              style: const TextStyle(
                                fontSize: 20,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                          StatusChip(o.status),
                        ],
                      ),
                      const SizedBox(height: 4),
                      Text(
                        o.listingTitle,
                        style: const TextStyle(color: Brand.muted),
                      ),
                      const Divider(height: 24),
                      _row('Weight', '${formatKg(o.weightKg)} kg'),
                      _row('Buyer pays', formatRupees(o.amount)),
                      _row('Your payout', formatRupees(o.payout), bold: true),
                      _row('Placed on', o.placedOn),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Buyer',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 6),
                      Text('${o.buyerName} · ${o.buyerCity}'),
                      const SizedBox(height: 6),
                      if (o.buyerPhone != null)
                        Row(
                          children: [
                            const Icon(
                              Icons.phone,
                              size: 18,
                              color: Brand.muted,
                            ),
                            const SizedBox(width: 6),
                            SelectableText(o.buyerPhone!),
                          ],
                        )
                      else
                        const Text(
                          'Contact details appear once the buyer has paid.',
                          style: TextStyle(color: Brand.muted),
                        ),
                    ],
                  ),
                ),
              ),
              const SizedBox(height: 12),
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Timeline',
                        style: TextStyle(fontWeight: FontWeight.w700),
                      ),
                      const SizedBox(height: 8),
                      for (final e in o.events)
                        Padding(
                          padding: const EdgeInsets.symmetric(vertical: 6),
                          child: Row(
                            crossAxisAlignment: CrossAxisAlignment.start,
                            children: [
                              const Padding(
                                padding: EdgeInsets.only(top: 4),
                                child: Icon(
                                  Icons.circle,
                                  size: 10,
                                  color: Brand.red,
                                ),
                              ),
                              const SizedBox(width: 10),
                              Expanded(
                                child: Column(
                                  crossAxisAlignment: CrossAxisAlignment.start,
                                  children: [
                                    Text(
                                      statusStyle(e.status).text,
                                      style: const TextStyle(
                                        fontWeight: FontWeight.w600,
                                      ),
                                    ),
                                    if (e.note != null)
                                      Text(
                                        e.note!,
                                        style: const TextStyle(
                                          color: Brand.muted,
                                        ),
                                      ),
                                  ],
                                ),
                              ),
                              Text(
                                shortDateTime(e.at),
                                style: const TextStyle(
                                  color: Brand.muted,
                                  fontSize: 12,
                                ),
                              ),
                            ],
                          ),
                        ),
                    ],
                  ),
                ),
              ),
              if (o.canMarkPickedUp) ...[
                const SizedBox(height: 16),
                FilledButton.icon(
                  onPressed: _busy ? null : () => _markPickedUp(o),
                  icon: const Icon(Icons.local_shipping_outlined),
                  label: Text(_busy ? 'Updating…' : 'Mark picked up'),
                ),
              ],
            ],
          );
        },
      ),
    );
  }

  Widget _row(String label, String value, {bool bold = false}) => Padding(
    padding: const EdgeInsets.symmetric(vertical: 3),
    child: Row(
      children: [
        Expanded(
          child: Text(label, style: const TextStyle(color: Brand.muted)),
        ),
        Text(
          value,
          style: TextStyle(
            fontWeight: bold ? FontWeight.w800 : FontWeight.w500,
          ),
        ),
      ],
    ),
  );
}
