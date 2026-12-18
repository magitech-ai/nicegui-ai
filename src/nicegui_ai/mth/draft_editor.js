import {
  $createLineBreakNode, $createParagraphNode, $createTextNode, $getAdjacentNode,
  $getRoot, $getSelection, $isRangeSelection, $isTextNode, $setSelection,
  CLEAR_HISTORY_COMMAND, COMMAND_PRIORITY_HIGH, DELETE_CHARACTER_COMMAND,
  DecoratorNode, HISTORY_PUSH_TAG, SKIP_DOM_SELECTION_TAG, TextNode,
  createEditor, createEmptyHistoryState, registerHistory, registerPlainText,
} from 'nicegui-ai-lexical';

// Keep the submitted spelling independent of the compact, visual label.
class Chip extends DecoratorNode {
  static getType() { return 'draft-chip'; }
  static clone(node) { return new Chip(node.kind, node.token, node.__key); }
  constructor(kind, token, key) {
    super(key);
    this.kind = kind;
    this.token = token;
  }
  getTextContent() { return this.token; }
  isKeyboardSelectable() { return false; }
  createDOM() {
    const el = document.createElement('span');
    el.dataset.composerChip = this.kind;
    el.title = this.token;
    el.setAttribute('aria-label', this.token);
    if (this.kind === 'file' || this.kind === 'session') {
      const name = this.token.slice(1).replace(/^"|"$/g, '');
      const label = this.kind === 'file' ? name.match(/[^/\\]+[/\\]?$/)?.[0] : name;
      el.textContent = '@' + (label || name);
    } else {
      el.textContent = this.token;
    }
    return el;
  }
  updateDOM() { return false; }
}

// Plain text uses one paragraph with explicit line breaks. Lexical offsets
// count UTF-16 units, whereas the host indexes Python strings by code point.
function $caret() {
  const selection = $getSelection();
  if (!$isRangeSelection(selection)) return null;
  if (!selection.isCollapsed()) return {offset: null, afterChip: false};
  const point = selection.focus;
  const node = point.getNode();
  const siblings = $isTextNode(node) ? node.getPreviousSiblings() : node.getChildren().slice(0, point.offset);
  const prefix = siblings.map(n => n.getTextContent()).join('') +
    ($isTextNode(node) ? node.getTextContent().slice(0, point.offset) : '');
  // Backspacing a separator keeps the actual caret but must not reopen the chip.
  return {offset: [...prefix].length, afterChip: $getAdjacentNode(point, true) instanceof Chip};
}

function $selectAt(paragraph, offset) {
  for (const child of paragraph.getChildren()) {
    const size = child.getTextContentSize();
    if (offset <= size) {
      if ($isTextNode(child)) child.select(offset, offset);
      else paragraph.select(child.getIndexWithinParent() + Number(offset > 0));
      return;
    }
    offset -= size;
  }
  paragraph.selectEnd();
}

function $appendText(paragraph, text) {
  text.split('\n').forEach((line, index) => {
    if (index) paragraph.append($createLineBreakNode());
    if (line) paragraph.append($createTextNode(line));
  });
}

export default {
  props: {
    modelValue: String, placeholder: String, revision: Number, completion: Object,
    disable: Boolean, loopback: Boolean, hints: Object, skills: Array, files: Array, sessions: Array,
  },
  template: `<div role="textbox" :contenteditable="!disable" aria-multiline="true" :aria-disabled="!!disable"
    :aria-placeholder="placeholder" :data-placeholder="placeholder"
    spellcheck="true" @keydown.capture="key" @keydown="containKeys" @keyup="containKeys"
    @focus="resumeDraft" @blur="clearSelection" @pointerdown="placeCaret"/>`,
  mounted() {
    const editor = createEditor({ namespace: 'MthDraft', nodes: [Chip], editable: !this.disable });
    this.editor = editor;
    editor.setRootElement(this.$el);
    this.remove = [
      registerPlainText(editor),
      registerHistory(editor, createEmptyHistoryState(), 350, Date.now, undefined, 100),
      editor.registerNodeTransform(TextNode, node => {
        if (editor.isComposing() || node.getPreviousSibling() || node.getParent()?.getPreviousSibling()) return;
        const match = /^(\/[^\s]+)(?=\s)/.exec(node.getTextContent());
        if (match && this.hints?.[match[1]]) {
          node.splitText(match[1].length)[0].replace(new Chip('command', match[1]));
        }
      }),
      editor.registerNodeTransform(Chip, chip => {
        if (chip.kind === 'command' && (chip.getPreviousSibling() || chip.getParent()?.getPreviousSibling())) {
          chip.replace($createTextNode(chip.token));
        }
      }),
      editor.registerCommand(DELETE_CHARACTER_COMMAND, backward => {
        const selection = $getSelection();
        if (!$isRangeSelection(selection) || !selection.isCollapsed()) return false;
        const node = $getAdjacentNode(selection.focus, backward);
        const el = node instanceof Chip && node.kind === 'command' && editor.getElementByKey(node.getKey());
        if (!el || el === this.selected) {
          this.clearSelection();
          return false;
        }
        this.clearSelection();
        this.selected = el;
        el.setAttribute('data-selected', '');
        return true;
      }, COMMAND_PRIORITY_HIGH),
      editor.registerUpdateListener(({editorState, tags}) => {
        if (!editor.isComposing()) editorState.read(() => this.read(tags.has('host')));
      }),
    ];
    this.restore();
  },
  beforeUnmount() {
    this.remove.forEach(dispose => dispose());
    this.editor.setRootElement(null);
  },
  watch: {
    revision() { this.restore(); },
    disable(value) { this.editor.setEditable(!value); },
    // Catalogs can arrive after a saved draft. Never reseed a live edit.
    hints() { this.refreshSeed(); },
    sessions() { this.refreshSeed(); },
    files() { this.refreshSeed(); },
    skills() { this.refreshSeed(); },
  },
  methods: {
    focus() { this.editor.focus(); },
    placeCaret() {
      this.resumeAtEnd = false;
      this.clearSelection();
    },
    resumeDraft() {
      // Tab and host focus resume a restored draft. A pointer chooses
      // its own position, and later focus preserves the user's selection.
      if (!this.resumeAtEnd) return;
      this.resumeAtEnd = false;
      this.editor.update(() => $getRoot().selectEnd(), {discrete: true, tag: 'host'});
    },
    revealSelection() {
      this.$el.closest('.mth-composer')
        ?.querySelector('[data-draft-menu]:not(.hidden) [aria-selected="true"]')
        ?.scrollIntoView({block: 'nearest'});
    },
    containKeys(event) {
      // Match native form controls for global keyboard handlers. Local
      // Lexical handlers on this element still receive the event.
      if (event.isComposing || event.keyCode === 229 ||
          !(event.ctrlKey || event.metaKey || event.altKey || event.key === 'Escape')) {
        event.stopPropagation();
      }
    },
    refreshSeed() {
      if (this.seeded && this.text && this.$el !== document.activeElement) this.restore();
    },
    clearSelection() {
      this.selected?.removeAttribute('data-selected');
      this.selected = null;
    },
    key(event) {
      if (event.isComposing || event.keyCode === 229 || this.editor.isComposing()) return;
      const {key, shiftKey, ctrlKey, metaKey} = event;
      if (!['Backspace', 'Delete'].includes(key)) this.clearSelection();
      const open = this.$el.closest('.mth-composer')?.querySelector('[data-draft-menu]:not(.hidden)');
      let action;
      if (key === 'Enter' && (!shiftKey || ctrlKey || metaKey)) action = 'enter';
      else if (open && !shiftKey && !ctrlKey && !metaKey && !event.altKey) {
        action = {Tab: 'complete', ArrowDown: 'next', ArrowUp: 'previous', Escape: 'dismiss'}[key];
      }
      if (!action) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      if (!event.repeat || action === 'next' || action === 'previous') this.$emit(action, {ctrlKey, shiftKey});
    },
    read(host) {
      const root = $getRoot();
      const text = root.getTextContent();
      const caret = $caret();
      const changed = text !== this.text;
      const first = root.getFirstChild()?.getFirstChild();
      const hint = first instanceof Chip && first.kind === 'command' && !text.slice(first.token.length).trim()
        ? this.hints[first.token] : '';
      this.$el.toggleAttribute('data-empty', !text);
      const paragraph = this.$el.querySelector('p');
      if (hint) paragraph?.setAttribute('data-hint', hint);
      else paragraph?.removeAttribute('data-hint');
      if (!host && changed) {
        this.seeded = false;
        this.$emit('update:modelValue', text);
      }
      const moved = caret && (caret.offset !== this.caret?.offset || caret.afterChip !== this.caret?.afterChip);
      if (!host && (changed || moved)) {
        this.$emit(changed ? 'edited' : 'moved', caret ?? {offset: null, afterChip: false});
      }
      this.text = text;
      this.caret = caret;
    },
    restore() {
      const editor = this.editor;
      const text = this.modelValue || '';
      const edit = this.completion;
      this.seeded = !edit;
      const focused = this.$el === document.activeElement || !!edit;
      this.resumeAtEnd = !focused && !!text;
      const tags = ['host'];
      if (edit) tags.push(HISTORY_PUSH_TAG);
      if (!focused) tags.push(SKIP_DOM_SELECTION_TAG);
      this.clearSelection();
      editor.update(() => {
        const root = $getRoot();
        const paragraph = $createParagraphNode();
        root.clear().append(paragraph);
        // Restore only recognized draft tokens. Ordinary pasted text never
        // becomes an HTML fragment, a command invocation, or a hidden id.
        const trigger = /(?:^|(?<=\s))(@(?:"[^"\n]+"|[^\s"]+)|\$[a-z][a-z0-9_-]*)(?=\s|$)/gu;
        let from = 0;
        for (const match of text.matchAll(trigger)) {
          const token = match[0];
          const name = token.slice(1).replace(/^"|"$/g, '');
          let kind;
          if (edit && edit.token === token && [...text.slice(0, match.index)].length === edit.start) {
            if (edit.kind !== 'drill') kind = edit.kind;
          } else if (token.startsWith('$')) {
            if (this.skills?.includes(name)) kind = 'skill';
          } else if (this.sessions?.includes(name)) kind = 'session';
          else if (this.files?.includes(name) || name.includes('/') || token.startsWith('@"')) kind = 'file';
          if (!kind) continue;
          $appendText(paragraph, text.slice(from, match.index));
          paragraph.append(new Chip(kind, token));
          from = match.index + token.length;
        }
        $appendText(paragraph, text.slice(from));
        if (focused) $selectAt(paragraph, edit ? [...text].slice(0, edit.caret).join('').length : text.length);
        else $setSelection(null);
      }, {discrete: true, tag: tags});
      if (!edit) editor.dispatchCommand(CLEAR_HISTORY_COMMAND);
      else this.$el.focus({preventScroll: true});
    },
  },
};
