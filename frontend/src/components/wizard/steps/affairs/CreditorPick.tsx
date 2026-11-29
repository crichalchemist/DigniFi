/**
 * The pick on lines 6, 7 and 8 (P3, R-9, R-27): copies from a confirmed debt on Amounts Owed, once,
 * at the time of the pick, and every copied box stays the filer's to change. On lines 6 and 7 it
 * copies the creditor's name and address, the amount owed when above $0, and the debt's id; a
 * later pick of a debt with no amount owed clears only an amount the last pick copied and the
 * filer left as it was (`_pickedOwed`, the browser's own), so no creditor's amount stays beside
 * another creditor (T5-OWED). On line 8 the name and address boxes are the insider's, so it writes
 * only the debt's id and the reason box: the creditor's lines go before any reason already typed
 * and replace only the lines its last pick put there (`_pickedReason`, the browser's own). The
 * browser's own copies never survive a reload, so without one a pick takes the last copy from the
 * listed debt the row's id names (FR-PICK-RELOAD). A line 8 pick whose reason would pass the
 * record's ceiling, or of a debt with no name or address while a last copy stands, changes nothing,
 * so the pick and the reason box never name two creditors (T5-L8-REFUSE). No tick is set from a
 * debt's type.
 */
import { FormSelect } from '../../../common';
import {
  AFFAIRS_PICK_L8_INFO,
  AFFAIRS_PICK_LABEL,
  AFFAIRS_PICK_PLACEHOLDER,
  AFFAIRS_PICK_TYPE_OWN,
  LANDLORD_PICK_HINT,
  NAMELESS_DEBT,
} from '../../../../constants/copy';
import type { AffairsRow, DebtRow } from '../../../../types/api';
import { claimRowName } from '../claims/claimNames';

type PickList = 'l6_rows' | 'l7_rows' | 'l8_rows';

// The record's hard ceiling on a text cell (FinancialAffairsAnswers.TEXT_CEILING, counted in
// characters; a JS length is never fewer): more is a 400 for the whole step 10 save, and autosave
// would send that body again, so a line 8 pick that would pass it changes nothing
const TEXT_CEILING = 500;

/** The debts a pick offers: saved and confirmed (a draft's id is pruned at the next save, R-9) */
function confirmedDebts(debts: DebtRow[]): DebtRow[] {
  return debts.filter((debt) => debt.id != null && !debt.is_draft);
}

/** The creditor's name, street, street 2 and "City, ST ZIP", one a line, blanks left out */
function creditorLines(debt: DebtRow): string {
  const part = (value: string | undefined) => (value ?? '').trim();
  const cityState = [part(debt.city), part(debt.state)].filter(Boolean).join(', ');
  const cityLine = [cityState, part(debt.zip_code)].filter(Boolean).join(' ');
  return [part(debt.creditor_name), part(debt.street_address), part(debt.street_2), cityLine]
    .filter(Boolean)
    .join('\n');
}

/** The amount owed a pick of the debt copies: above $0 only, to the cent */
function copiedOwed(debt: DebtRow): string | undefined {
  // The wizard holds hydrated numbers; a string from elsewhere reads the same
  const owed = Number(debt.amount_owed);
  return owed > 0 ? owed.toFixed(2) : undefined;
}

/**
 * What a pick writes into the row, or null when it changes nothing. `previous` is the listed debt
 * the row's id names: the browser's own copies never survive a reload, so without one the last
 * pick's copy is what a pick of that debt would have written (FR-PICK-RELOAD).
 */
function picked(
  list: PickList,
  row: AffairsRow,
  debt: DebtRow,
  previous: DebtRow | undefined
): Partial<AffairsRow> | null {
  const debtId = String(debt.id);
  if (list === 'l8_rows') {
    const lines = creditorLines(debt);
    const last = row._pickedReason ?? (previous ? creditorLines(previous) : undefined);
    // A debt with no name or address has no lines to put in place of the last pick's, so the pick
    // waits rather than name one creditor beside another's lines (T5-L8-REFUSE)
    if (lines === '') return last ? null : { debt_id: debtId };
    const reason = row.reason ?? '';
    let next: string;
    if (reason.trim() === '' || reason === last) next = lines;
    else if (last && reason.startsWith(`${last}\n`)) {
      next = `${lines}\n${reason.slice(last.length + 1)}`;
    } else next = `${lines}\n${reason}`;
    // The filer's words are never cut, and the pick never moves without its lines
    if (next.length > TEXT_CEILING) return null;
    return { debt_id: debtId, reason: next, _pickedReason: lines };
  }
  // A stored 0 is a blank box on Amounts Owed, so it is never copied, and an amount the last pick
  // copied goes with that creditor unless the filer has changed it
  const owed = copiedOwed(debt);
  const lastCopy = row._pickedOwed ?? (previous ? copiedOwed(previous) : undefined);
  let amount: Partial<AffairsRow>;
  if (owed !== undefined) amount = { owed, _pickedOwed: owed };
  else if (lastCopy !== undefined && row.owed === lastCopy) {
    amount = { owed: '', _pickedOwed: undefined };
  } else amount = { _pickedOwed: undefined };
  return {
    debt_id: debtId,
    name: debt.creditor_name ?? '',
    street: debt.street_address ?? '',
    street_2: debt.street_2 ?? '',
    city: debt.city ?? '',
    state: debt.state ?? '',
    zip: debt.zip_code ?? '',
    ...amount,
  };
}

export function CreditorPick({
  list,
  name,
  row,
  debts,
  change,
}: {
  list: PickList;
  /** The select's control name, `<list>_<i>_pick` */
  name: string;
  row: AffairsRow;
  debts: DebtRow[];
  change: (changes: Partial<AffairsRow>) => void;
}) {
  const choices = confirmedDebts(debts);
  if (choices.length === 0) return null;
  const options = choices.map((debt) => ({
    value: String(debt.id),
    label: claimRowName(debt.creditor_name, NAMELESS_DEBT),
  }));
  // A stored id that names no listed debt (a debts-only save leaves one until the next step 10
  // save prunes it, PF-3) shows as nothing copied, and stays in the row as it is
  const previous = choices.find((debt) => String(debt.id) === row.debt_id);
  const chosen = previous ? row.debt_id : '';
  return (
    <>
      <FormSelect
        label={AFFAIRS_PICK_LABEL}
        name={name}
        options={options}
        placeholder={AFFAIRS_PICK_PLACEHOLDER}
        helpText={LANDLORD_PICK_HINT}
        value={chosen}
        onChange={(value) => {
          const debt = choices.find((candidate) => String(candidate.id) === value);
          const changes = debt ? picked(list, row, debt, previous) : { debt_id: '' };
          if (changes !== null) change(changes);
        }}
      />
      <p className="form-help-text">{AFFAIRS_PICK_TYPE_OWN}</p>
      {list === 'l8_rows' && <p className="form-help-text">{AFFAIRS_PICK_L8_INFO}</p>}
    </>
  );
}
