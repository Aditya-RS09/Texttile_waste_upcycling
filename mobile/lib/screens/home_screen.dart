// After login: two tabs (My listings, My orders) and the "Post scrap" button.

import 'package:flutter/material.dart';

import '../app_scope.dart';
import '../theme.dart';
import 'listings_tab.dart';
import 'orders_tab.dart';
import 'post_scrap_screen.dart';

class HomeScreen extends StatefulWidget {
  const HomeScreen({super.key});

  @override
  State<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends State<HomeScreen> {
  int _tab = 0;
  final _listings = GlobalKey<ListingsTabState>();

  Future<void> _postScrap() async {
    final messenger = ScaffoldMessenger.of(context);
    final result = await Navigator.of(context).push<PostResult>(
      MaterialPageRoute(builder: (_) => const PostScrapScreen()),
    );
    if (result == null) return;
    setState(() => _tab = 0);
    _listings.currentState?.reload();
    messenger.showSnackBar(
      SnackBar(
        content: Text(
          '${result.listing.code} is live · posted in ${result.took.inSeconds} s',
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    final session = AppScope.of(context).session;
    return Scaffold(
      appBar: AppBar(
        title: const Text('REWEAVE'),
        actions: [
          PopupMenuButton<String>(
            tooltip: 'Account',
            icon: const Icon(Icons.account_circle_outlined),
            onSelected: (value) {
              if (value == 'logout') session.logout();
            },
            itemBuilder: (_) => [
              PopupMenuItem<String>(
                enabled: false,
                child: Text(
                  '${session.user?.name ?? ''}\n${session.user?.email ?? ''}',
                  style: const TextStyle(color: Brand.text),
                ),
              ),
              const PopupMenuItem<String>(
                value: 'logout',
                child: Text('Log out'),
              ),
            ],
          ),
        ],
      ),
      body: IndexedStack(
        index: _tab,
        children: [
          ListingsTab(key: _listings, onPost: _postScrap),
          const OrdersTab(),
        ],
      ),
      floatingActionButton: _tab == 0
          ? FloatingActionButton.extended(
              onPressed: _postScrap,
              backgroundColor: Brand.red,
              foregroundColor: Colors.white,
              icon: const Icon(Icons.photo_camera),
              label: const Text('Post scrap'),
            )
          : null,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _tab,
        onDestinationSelected: (i) => setState(() => _tab = i),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.grid_view_outlined),
            selectedIcon: Icon(Icons.grid_view),
            label: 'My listings',
          ),
          NavigationDestination(
            icon: Icon(Icons.receipt_long_outlined),
            selectedIcon: Icon(Icons.receipt_long),
            label: 'My orders',
          ),
        ],
      ),
    );
  }
}
