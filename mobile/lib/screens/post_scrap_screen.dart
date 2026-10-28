// Post scrap: the core flow (PPT slide 13), target under 60 seconds.
//
//   1. photo (camera or gallery)
//   2. weight, fibre, colour  -> "Generate listing"
//        POST /api/uploads/photo  -> photoUrl + swatch
//        POST /api/ai/describe    -> draft (AI, or a rule-based starter draft without a key)
//   3. edit the draft          -> "Publish lot"
//        POST /api/listings with the draft + photoUrl + swatch + aiDraftToken
//
// A stopwatch runs from opening the screen to publishing, and the result
// ("posted in 42 s") is shown, which is how the 60 s target gets measured.

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../api/models.dart';
import '../app_scope.dart';
import '../photo_picker.dart';
import '../theme.dart';
import '../widgets/common.dart' as ui;

class PostResult {
  PostResult(this.listing, this.took);
  final Listing listing;
  final Duration took;
}

// same choices as the web Browse filter (flow/src/data/listings.js) + denim
const fibres = [
  'Cotton',
  'Cotton jersey',
  'Denim',
  'Poly-cotton',
  'Linen',
  'Silk blend',
  'Nylon',
  'Polyester',
  'Other',
];

class PostScrapScreen extends StatefulWidget {
  const PostScrapScreen({super.key});

  @override
  State<PostScrapScreen> createState() => _PostScrapScreenState();
}

class _PostScrapScreenState extends State<PostScrapScreen> {
  final _stopwatch = Stopwatch()..start();
  final _basicsKey = GlobalKey<FormState>();
  final _draftKey = GlobalKey<FormState>();

  PickedPhoto? _photo;
  UploadedPhoto?
  _uploaded; // reused if the seller regenerates with the same photo
  final _weight = TextEditingController();
  final _colour = TextEditingController();
  String _fibre = fibres.first;

  ListingDraft? _draft;
  final _title = TextEditingController();
  final _description = TextEditingController();
  final _price = TextEditingController();
  final _tags = TextEditingController();
  String _grade = 'B';

  String? _busy; // what we're waiting for, shown on the button
  String? _error;

  @override
  void dispose() {
    for (final c in [_weight, _colour, _title, _description, _price, _tags]) {
      c.dispose();
    }
    super.dispose();
  }

  bool get _hasWork => _photo != null || _draft != null;

  Future<void> _pick(ImageSource source) async {
    final picker = AppScope.of(context).picker;
    try {
      final photo = await picker.pick(source);
      if (photo == null || !mounted) return; // cancelled
      setState(() {
        _photo = photo;
        _uploaded = null; // a new photo needs a new upload and a new draft
        _draft = null;
        _error = null;
      });
    } catch (e) {
      if (mounted) {
        setState(
          () => _error =
              "Couldn't open the ${source == ImageSource.camera ? 'camera' : 'gallery'}: $e",
        );
      }
    }
  }

  Future<void> _generate() async {
    setState(() => _error = null);
    if (_photo == null) {
      setState(() => _error = 'Add a photo of the fabric first.');
      return;
    }
    if (!_basicsKey.currentState!.validate()) return;
    final api = AppScope.of(context).api;
    try {
      setState(() => _busy = 'Uploading photo…');
      _uploaded ??= await api.uploadPhoto(_photo!.bytes, _photo!.filename);
      setState(() => _busy = 'Writing your listing…');
      final draft = await api.describe(
        photoUrl: _uploaded!.photoUrl,
        weightKg: double.parse(_weight.text.trim()),
        fibre: _fibre,
        colour: _colour.text.trim(),
      );
      setState(() {
        _draft = draft;
        _title.text = draft.title;
        _description.text = draft.description;
        _price.text = draft.pricePerKg.toStringAsFixed(
          draft.pricePerKg % 1 == 0 ? 0 : 2,
        );
        _tags.text = draft.tags.join(', ');
        _grade = draft.qualityGrade;
      });
    } on ApiException catch (e) {
      setState(() => _error = e.message);
    } finally {
      if (mounted) setState(() => _busy = null);
    }
  }

  Future<void> _publish() async {
    setState(() => _error = null);
    if (!_draftKey.currentState!.validate()) return;
    final api = AppScope.of(context).api;
    final navigator = Navigator.of(context);
    final draft = _draft!;
    // Start from the draft (weight, fibre, weave, goodFor, bestBuyers...) and apply the edits.
    // aiDraftToken lets the server tell whether the AI's title + description were kept.
    final body = <String, dynamic>{
      ...draft.raw,
      'title': _title.text.trim(),
      'description': _description.text.trim(),
      'qualityGrade': _grade,
      'pricePerKg': double.parse(_price.text.trim()),
      'tags': [
        for (final t in _tags.text.split(','))
          if (t.trim().isNotEmpty) t.trim(),
      ],
      'photoUrl': _uploaded!.photoUrl,
      'swatch': _uploaded!.swatch,
      'aiDraftToken': draft.draftToken,
      'status': 'live',
    };
    try {
      setState(() => _busy = 'Publishing…');
      final listing = await api.publish(body);
      _stopwatch.stop();
      navigator.pop(PostResult(listing, _stopwatch.elapsed));
    } on ApiException catch (e) {
      setState(() {
        _error = e.message;
        _busy = null;
      });
    }
  }

  Future<bool> _confirmLeave() async {
    final leave = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Discard this lot?'),
        content: const Text('Your photo and draft will be lost.'),
        actions: [
          TextButton(
            onPressed: () => Navigator.pop(ctx, false),
            child: const Text('Keep editing'),
          ),
          TextButton(
            onPressed: () => Navigator.pop(ctx, true),
            child: const Text('Discard'),
          ),
        ],
      ),
    );
    return leave ?? false;
  }

  @override
  Widget build(BuildContext context) {
    final busy = _busy != null;
    return PopScope(
      canPop: !_hasWork,
      onPopInvokedWithResult: (didPop, _) async {
        if (didPop) return;
        final navigator = Navigator.of(context);
        if (await _confirmLeave()) navigator.pop();
      },
      child: Scaffold(
        appBar: AppBar(title: const Text('Post scrap')),
        body: ListView(
          padding: const EdgeInsets.all(16),
          children: [
            if (_error != null) ...[
              ui.Banner(_error!, error: true),
              const SizedBox(height: 12),
            ],

            // ---------------------------------------------------------------- 1. photo
            _section('1  Photo'),
            if (_photo == null)
              Card(
                child: Padding(
                  padding: const EdgeInsets.all(16),
                  child: Column(
                    children: [
                      const Icon(
                        Icons.photo_camera_outlined,
                        size: 40,
                        color: Brand.muted,
                      ),
                      const SizedBox(height: 8),
                      const Text(
                        'One clear photo of the fabric in daylight',
                        style: TextStyle(color: Brand.muted),
                      ),
                      const SizedBox(height: 12),
                      Row(
                        children: [
                          Expanded(
                            child: FilledButton.icon(
                              onPressed: busy
                                  ? null
                                  : () => _pick(ImageSource.camera),
                              icon: const Icon(Icons.photo_camera),
                              label: const Text('Take photo'),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Expanded(
                            child: OutlinedButton.icon(
                              onPressed: busy
                                  ? null
                                  : () => _pick(ImageSource.gallery),
                              icon: const Icon(Icons.photo_library_outlined),
                              label: const Text('From gallery'),
                            ),
                          ),
                        ],
                      ),
                    ],
                  ),
                ),
              )
            else
              Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  ClipRRect(
                    borderRadius: BorderRadius.circular(14),
                    child: Image.memory(
                      _photo!.bytes,
                      height: 220,
                      fit: BoxFit.cover,
                      semanticLabel: 'Selected fabric photo',
                      // a format the device can't preview still uploads fine; the server decodes it
                      errorBuilder: (_, _, _) => Container(
                        height: 220,
                        color: Brand.line,
                        alignment: Alignment.center,
                        child: Text(_photo!.filename),
                      ),
                    ),
                  ),
                  Align(
                    alignment: Alignment.centerRight,
                    child: TextButton.icon(
                      onPressed: busy ? null : () => _pick(ImageSource.gallery),
                      icon: const Icon(Icons.swap_horiz),
                      label: const Text('Change photo'),
                    ),
                  ),
                ],
              ),
            const SizedBox(height: 16),

            // ---------------------------------------------------------------- 2. basics
            _section('2  About the lot'),
            Form(
              key: _basicsKey,
              child: Column(
                children: [
                  TextFormField(
                    controller: _weight,
                    decoration: const InputDecoration(
                      labelText: 'Weight of the lot',
                      suffixText: 'kg',
                    ),
                    keyboardType: const TextInputType.numberWithOptions(
                      decimal: true,
                    ),
                    validator: (v) {
                      final kg = double.tryParse((v ?? '').trim());
                      if (kg == null) {
                        return 'Enter the weight in kg, e.g. 12.5';
                      }
                      if (kg <= 0 || kg > 10000) {
                        return 'Weight must be between 0 and 10,000 kg.';
                      }
                      return null;
                    },
                  ),
                  const SizedBox(height: 12),
                  DropdownButtonFormField<String>(
                    initialValue: _fibre,
                    decoration: const InputDecoration(labelText: 'Fibre'),
                    items: [
                      for (final f in fibres)
                        DropdownMenuItem(value: f, child: Text(f)),
                    ],
                    onChanged: busy
                        ? null
                        : (v) => setState(() => _fibre = v ?? _fibre),
                  ),
                  const SizedBox(height: 12),
                  TextFormField(
                    controller: _colour,
                    decoration: const InputDecoration(
                      labelText: 'Colour (optional)',
                      hintText: 'e.g. Pastel blue',
                    ),
                    textCapitalization: TextCapitalization.sentences,
                  ),
                ],
              ),
            ),
            const SizedBox(height: 16),
            FilledButton.icon(
              onPressed: busy ? null : _generate,
              icon: const Icon(Icons.auto_awesome),
              label: Text(
                _busy != null && _draft == null
                    ? _busy!
                    : (_draft == null ? 'Generate listing' : 'Generate again'),
              ),
            ),

            // ---------------------------------------------------------------- 3. draft
            if (_draft != null) ...[
              const SizedBox(height: 24),
              _section(
                _draft!.source == 'ai'
                    ? '3  Check what the AI wrote'
                    : '3  Check your starter draft',
              ),
              if (_draft!.notice != null) ...[
                ui.Banner(_draft!.notice!),
                const SizedBox(height: 12),
              ],
              Form(
                key: _draftKey,
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    TextFormField(
                      controller: _title,
                      decoration: const InputDecoration(labelText: 'Title'),
                      validator: (v) => (v ?? '').trim().length < 3
                          ? 'At least 3 characters.'
                          : null,
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _description,
                      decoration: const InputDecoration(
                        labelText: 'Description',
                      ),
                      maxLines: 4,
                      validator: (v) => (v ?? '').trim().length < 10
                          ? 'At least 10 characters.'
                          : null,
                    ),
                    const SizedBox(height: 12),
                    const Text(
                      'Quality grade',
                      style: TextStyle(fontWeight: FontWeight.w600),
                    ),
                    const SizedBox(height: 6),
                    SegmentedButton<String>(
                      segments: const [
                        ButtonSegment(value: 'A', label: Text('A · Premium')),
                        ButtonSegment(value: 'B', label: Text('B · Usable')),
                        ButtonSegment(value: 'C', label: Text('C · Small')),
                      ],
                      selected: {_grade},
                      onSelectionChanged: busy
                          ? null
                          : (s) => setState(() => _grade = s.first),
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _price,
                      decoration: InputDecoration(
                        labelText: 'Price per kg',
                        prefixText: '₹ ',
                        helperText: _draft!.priceRange.length == 2
                            ? 'Suggested ${formatRupees(_draft!.priceRange[0])}–${formatRupees(_draft!.priceRange[1])} per kg'
                            : null,
                      ),
                      keyboardType: const TextInputType.numberWithOptions(
                        decimal: true,
                      ),
                      validator: (v) {
                        final price = double.tryParse((v ?? '').trim());
                        return price == null || price <= 0
                            ? 'Enter a price per kg.'
                            : null;
                      },
                    ),
                    const SizedBox(height: 12),
                    TextFormField(
                      controller: _tags,
                      decoration: const InputDecoration(
                        labelText: 'Tags',
                        helperText:
                            'Comma separated, e.g. cotton, poplin, pastel',
                      ),
                    ),
                    const SizedBox(height: 20),
                    FilledButton.icon(
                      onPressed: busy ? null : _publish,
                      icon: const Icon(Icons.check),
                      label: Text(
                        _busy == 'Publishing…' ? 'Publishing…' : 'Publish lot',
                      ),
                    ),
                  ],
                ),
              ),
            ],
            const SizedBox(height: 32),
          ],
        ),
      ),
    );
  }

  Widget _section(String text) => Padding(
    padding: const EdgeInsets.only(bottom: 8),
    child: Text(
      text.toUpperCase(),
      style: const TextStyle(
        fontSize: 12,
        fontWeight: FontWeight.w700,
        letterSpacing: 1.2,
        color: Brand.muted,
      ),
    ),
  );
}
