// Public Lexical surface used by draft_editor.js. The wheel ships this bundle locally.
export {
  $createLineBreakNode, $createParagraphNode, $createTextNode, $getAdjacentNode,
  $getRoot, $getSelection, $isRangeSelection, $isTextNode, $setSelection,
  CLEAR_HISTORY_COMMAND, COMMAND_PRIORITY_HIGH, DELETE_CHARACTER_COMMAND,
  DecoratorNode, HISTORY_PUSH_TAG, SKIP_DOM_SELECTION_TAG, TextNode, createEditor,
} from 'lexical';
export { createEmptyHistoryState, registerHistory } from '@lexical/history';
export { registerPlainText } from '@lexical/plain-text';
