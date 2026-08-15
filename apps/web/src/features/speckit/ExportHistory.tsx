import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { ExportSummaryDto, listExports } from './api/speckitClient';

interface ExportHistoryProps {
  projectId: string;
}

/** Browsable, immutable export version history (feature 015, FR-012/FR-013). */
export function ExportHistory({ projectId }: ExportHistoryProps) {
  const { t } = useLocaleContext();
  const [exports, setExports] = useState<ExportSummaryDto[]>([]);

  useEffect(() => {
    listExports(projectId).then(setExports).catch(() => setExports([]));
  }, [projectId]);

  return (
    <section className="speckit-export-history">
      <h2>{t.speckitExportHistoryTitle}</h2>
      {exports.length === 0 ? (
        <p>{t.speckitNoExports}</p>
      ) : (
        <ul>
          {exports.map((exp) => (
            <li key={exp.id}>
              <span>{exp.version_label}</span> — <span>{exp.created_at}</span>
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
