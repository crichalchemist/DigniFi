import { AFFAIRS_YEAR_PROMPT } from '../../../../constants/copy';
import { fill } from '../assets/assetGaps';

/**
 * Lines 4's and 5's amounts were saved for another year than this one (R-4): shown once, above
 * line 4's question, and never a gap. Both years are the server's, never the browser clock's.
 */
export function YearPrompt({ l4Year, fillYear }: { l4Year: number | null; fillYear: number }) {
  if (l4Year == null || l4Year === fillYear) return null;
  return (
    <div className="info-box">
      <p className="info-message">
        {fill(AFFAIRS_YEAR_PROMPT, {
          entered_year: String(l4Year),
          this_year: String(fillYear),
        })}
      </p>
    </div>
  );
}
