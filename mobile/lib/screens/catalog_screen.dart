import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n/l10n.dart';
import '../models/category.dart';
import '../services/api_client.dart';
import '../theme/app_theme.dart';
import '../widgets/product_feed.dart';

class CatalogScreen extends StatefulWidget {
  const CatalogScreen({super.key});

  @override
  State<CatalogScreen> createState() => _CatalogScreenState();
}

class _CatalogScreenState extends State<CatalogScreen> {
  final TextEditingController _searchController = TextEditingController();
  final List<Category> _categories = [];

  Timer? _debounce;
  String _query = '';
  String _ordering = '-created_at';
  int? _categoryId;
  double? _minPrice;
  double? _maxPrice;
  bool _discountOnly = false;
  bool _loadingCategories = true;

  bool get _hasFilters =>
      _minPrice != null || _maxPrice != null || _discountOnly;

  static const Map<String, String> _sortKeys = {
    '-created_at': 'newest',
    'price': 'priceLow',
    '-price': 'priceHigh',
    'name': 'nameAZ',
  };

  @override
  void initState() {
    super.initState();
    _loadCategories();
  }

  @override
  void dispose() {
    _debounce?.cancel();
    _searchController.dispose();
    super.dispose();
  }

  Future<void> _loadCategories() async {
    try {
      final data = await context.read<ApiClient>().get(
        '/categories/',
        query: {'active': 1},
      );
      final raw = data is Map && data['results'] != null
          ? data['results']
          : data;
      if (!mounted) {
        return;
      }
      setState(() {
        _categories
          ..clear()
          ..addAll(Category.listFrom(raw));
      });
    } on ApiException {
      // Kategoriyalar yuklanmasa ham "Barchasi" bilan ishlashda davom etamiz.
    } finally {
      if (mounted) {
        setState(() => _loadingCategories = false);
      }
    }
  }

  void _onQueryChanged(String value) {
    _debounce?.cancel();
    _debounce = Timer(const Duration(milliseconds: 400), () {
      if (mounted && value != _query) {
        setState(() => _query = value);
      }
    });
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        bottom: false,
        child: Column(
          children: [
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 10, 16, 0),
              child: Row(
                children: [
                  Expanded(
                    child: Text(
                      context.tr('catalog'),
                      style: AppText.display(size: 24),
                    ),
                  ),
                  const SizedBox(width: 8),
                  _filterButton(),
                  PopupMenuButton<String>(
                    initialValue: _ordering,
                    onSelected: (value) =>
                        setState(() => _ordering = value),
                    color: Colors.white,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(12),
                    ),
                    itemBuilder: (context) => [
                      for (final entry in _sortKeys.entries)
                        PopupMenuItem(
                          value: entry.key,
                          child: Row(
                            children: [
                              Icon(
                                _ordering == entry.key
                                    ? Icons.radio_button_checked_rounded
                                    : Icons.radio_button_off_rounded,
                                size: 16,
                                color: _ordering == entry.key
                                    ? AppColors.red
                                    : AppColors.muted,
                              ),
                              const SizedBox(width: 8),
                              Text(
                                context.tr(entry.value),
                                style: AppText.body(size: 13),
                              ),
                            ],
                          ),
                        ),
                    ],
                    child: Container(
                      padding: const EdgeInsets.symmetric(
                        horizontal: 10,
                        vertical: 8,
                      ),
                      decoration: BoxDecoration(
                        color: AppColors.soft,
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: Row(
                        mainAxisSize: MainAxisSize.min,
                        children: [
                          const Icon(Icons.swap_vert_rounded, size: 17),
                          const SizedBox(width: 4),
                          Text(
                            context.tr(_sortKeys[_ordering] ?? 'newest'),
                            style: AppText.body(
                              size: 12,
                              weight: FontWeight.w500,
                            ),
                          ),
                        ],
                      ),
                    ),
                  ),
                ],
              ),
            ),
            Padding(
              padding: const EdgeInsets.fromLTRB(16, 12, 16, 10),
              child: TextField(
                controller: _searchController,
                onChanged: _onQueryChanged,
                textInputAction: TextInputAction.search,
                decoration: InputDecoration(
                  hintText: context.tr('searchHint'),
                  prefixIcon: const Icon(Icons.search_rounded, size: 20),
                  suffixIcon: _searchController.text.isEmpty
                      ? null
                      : IconButton(
                          onPressed: () {
                            _searchController.clear();
                            _onQueryChanged('');
                          },
                          icon: const Icon(Icons.close_rounded, size: 18),
                        ),
                ),
              ),
            ),
            SizedBox(
              height: 40,
              child: ListView(
                scrollDirection: Axis.horizontal,
                padding: const EdgeInsets.symmetric(horizontal: 16),
                children: [
                  _categoryChip(
                    label: context.tr('seeAll'),
                    selected: _categoryId == null,
                    onTap: () => setState(() => _categoryId = null),
                  ),
                  if (_loadingCategories)
                    const Padding(
                      padding: EdgeInsets.symmetric(horizontal: 12),
                      child: Center(
                        child: SizedBox(
                          width: 16,
                          height: 16,
                          child: CircularProgressIndicator(
                            strokeWidth: 2,
                            color: AppColors.red,
                          ),
                        ),
                      ),
                    ),
                  for (final category in _categories)
                    _categoryChip(
                      label: category.displayName,
                      selected: _categoryId == category.id,
                      onTap: () =>
                          setState(() => _categoryId = category.id),
                    ),
                ],
              ),
            ),
            const SizedBox(height: 10),
            Expanded(
              child: ProductFeed(
                categoryId: _categoryId,
                query: _query,
                ordering: _ordering,
                minPrice: _minPrice,
                maxPrice: _maxPrice,
                discountOnly: _discountOnly,
              ),
            ),
          ],
        ),
      ),
    );
  }

  Widget _filterButton() {
    return InkWell(
      onTap: _openFilters,
      borderRadius: BorderRadius.circular(10),
      child: Container(
        padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 8),
        decoration: BoxDecoration(
          color: _hasFilters ? AppColors.black : AppColors.soft,
          borderRadius: BorderRadius.circular(10),
        ),
        child: Row(
          mainAxisSize: MainAxisSize.min,
          children: [
            Icon(
              Icons.tune_rounded,
              size: 17,
              color: _hasFilters ? Colors.white : AppColors.ink,
            ),
            if (_hasFilters) ...[
              const SizedBox(width: 4),
              Container(
                width: 7,
                height: 7,
                decoration: const BoxDecoration(
                  color: AppColors.red,
                  shape: BoxShape.circle,
                ),
              ),
            ],
          ],
        ),
      ),
    );
  }

  Future<void> _openFilters() async {
    final result = await showModalBottomSheet<_FilterResult>(
      context: context,
      isScrollControlled: true,
      backgroundColor: Colors.white,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(20)),
      ),
      builder: (_) => _FilterSheet(
        initialMin: _minPrice,
        initialMax: _maxPrice,
        initialDiscountOnly: _discountOnly,
      ),
    );
    if (result == null || !mounted) {
      return;
    }
    setState(() {
      _minPrice = result.minPrice;
      _maxPrice = result.maxPrice;
      _discountOnly = result.discountOnly;
    });
  }

  Widget _categoryChip({
    required String label,
    required bool selected,
    required VoidCallback onTap,
  }) {
    return Padding(
      padding: const EdgeInsets.only(right: 8),
      child: InkWell(
        onTap: onTap,
        borderRadius: BorderRadius.circular(10),
        child: AnimatedContainer(
          duration: const Duration(milliseconds: 160),
          padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 9),
          decoration: BoxDecoration(
            color: selected ? AppColors.black : AppColors.soft,
            borderRadius: BorderRadius.circular(10),
          ),
          child: Text(
            label,
            style: AppText.body(
              size: 12,
              weight: FontWeight.w500,
              color: selected ? Colors.white : AppColors.ink,
            ),
          ),
        ),
      ),
    );
  }
}

class _FilterResult {
  const _FilterResult({
    required this.minPrice,
    required this.maxPrice,
    required this.discountOnly,
  });

  final double? minPrice;
  final double? maxPrice;
  final bool discountOnly;
}

class _FilterSheet extends StatefulWidget {
  const _FilterSheet({
    required this.initialMin,
    required this.initialMax,
    required this.initialDiscountOnly,
  });

  final double? initialMin;
  final double? initialMax;
  final bool initialDiscountOnly;

  @override
  State<_FilterSheet> createState() => _FilterSheetState();
}

class _FilterSheetState extends State<_FilterSheet> {
  late final TextEditingController _minController;
  late final TextEditingController _maxController;
  late bool _discountOnly;

  @override
  void initState() {
    super.initState();
    _minController = TextEditingController(
      text: widget.initialMin?.toStringAsFixed(0) ?? '',
    );
    _maxController = TextEditingController(
      text: widget.initialMax?.toStringAsFixed(0) ?? '',
    );
    _discountOnly = widget.initialDiscountOnly;
  }

  @override
  void dispose() {
    _minController.dispose();
    _maxController.dispose();
    super.dispose();
  }

  double? _parsePrice(String text) {
    final cleaned = text.replaceAll(RegExp(r'[^\d.]'), '');
    if (cleaned.isEmpty) {
      return null;
    }
    return double.tryParse(cleaned);
  }

  void _apply() {
    final min = _parsePrice(_minController.text);
    final max = _parsePrice(_maxController.text);
    Navigator.of(context).pop(
      _FilterResult(
        minPrice: min,
        maxPrice: max,
        discountOnly: _discountOnly,
      ),
    );
  }

  void _reset() {
    _minController.clear();
    _maxController.clear();
    setState(() => _discountOnly = false);
  }

  @override
  Widget build(BuildContext context) {
    final bottomInset = MediaQuery.viewInsetsOf(context).bottom;
    return Padding(
      padding: EdgeInsets.fromLTRB(20, 12, 20, 20 + bottomInset),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          Center(
            child: Container(
              width: 40,
              height: 4,
              decoration: BoxDecoration(
                color: AppColors.line,
                borderRadius: BorderRadius.circular(2),
              ),
            ),
          ),
          const SizedBox(height: 16),
          Text(
            context.tr('filters'),
            style: AppText.display(size: 18),
          ),
          const SizedBox(height: 16),
          Text(
            context.tr('priceRange'),
            style: AppText.body(size: 13, weight: FontWeight.w600),
          ),
          const SizedBox(height: 8),
          Row(
            children: [
              Expanded(
                child: TextField(
                  controller: _minController,
                  keyboardType: const TextInputType.numberWithOptions(
                    decimal: true,
                  ),
                  decoration: InputDecoration(
                    labelText: context.tr('minPrice'),
                    prefixIcon: const Icon(Icons.arrow_downward_rounded, size: 18),
                  ),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                child: TextField(
                  controller: _maxController,
                  keyboardType: const TextInputType.numberWithOptions(
                    decimal: true,
                  ),
                  decoration: InputDecoration(
                    labelText: context.tr('maxPrice'),
                    prefixIcon: const Icon(Icons.arrow_upward_rounded, size: 18),
                  ),
                ),
              ),
            ],
          ),
          const SizedBox(height: 14),
          InkWell(
            onTap: () => setState(() => _discountOnly = !_discountOnly),
            borderRadius: BorderRadius.circular(10),
            child: Container(
              padding: const EdgeInsets.symmetric(
                horizontal: 12,
                vertical: 12,
              ),
              decoration: BoxDecoration(
                color: _discountOnly ? AppColors.soft : Colors.white,
                borderRadius: BorderRadius.circular(10),
                border: Border.all(
                  color: _discountOnly ? AppColors.black : AppColors.line,
                ),
              ),
              child: Row(
                children: [
                  Icon(
                    _discountOnly
                        ? Icons.check_box_rounded
                        : Icons.check_box_outline_blank_rounded,
                    size: 20,
                    color: _discountOnly ? AppColors.red : AppColors.muted,
                  ),
                  const SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      context.tr('onlyDiscount'),
                      style: AppText.body(
                        size: 13,
                        weight: FontWeight.w500,
                      ),
                    ),
                  ),
                ],
              ),
            ),
          ),
          const SizedBox(height: 20),
          Row(
            children: [
              Expanded(
                child: OutlinedButton(
                  onPressed: _reset,
                  child: Text(context.tr('reset')),
                ),
              ),
              const SizedBox(width: 10),
              Expanded(
                flex: 2,
                child: FilledButton(
                  onPressed: _apply,
                  child: Text(context.tr('apply')),
                ),
              ),
            ],
          ),
        ],
      ),
    );
  }
}
