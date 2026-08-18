import { FileText } from '@phosphor-icons/react';
import { useEffect, useState } from 'react';
import { useLocaleContext } from '../../i18n/LocaleProvider';
import { DataTable } from '../../ui/DataTable';
import { ExportSummaryDto, listExports } from './api/speckitClient';

interface ExportHistoryProps {
  projectId: string;
}

/** Browsable, immutable export version history (feature 015, FR-012/FR-013). */
export function ExportHistory({ projectId }: ExportHistoryProps) {
  const { t, locale } = useLocaleContext();
  const [exports, setExports] = useState<ExportSummaryDto[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    setLoading(true);
    listExports(projectId)
      .then(setExports)
      .catch(() => setExports([]))
      .finally(() => setLoading(false));
  }, [projectId]);

  return (
    <section className="speckit-export-history">
      <h2>{t.speckitExportHistoryTitle}</h2>
      <DataTable
        caption={t.speckitExportHistoryTitle}
        loading={loading}
        columns={[
          { key: 'version_label', header: t.speckitExportVersionColumn },
          {
            key: 'created_at',
            header: t.speckitExportCreatedColumn,
            render: (item) =>
              new Intl.DateTimeFormat(locale, { dateStyle: 'medium', timeStyle: 'short' }).format(
                new Date(item.created_at),
              ),
          },
        ]}
        rows={exports}
        rowKey={(item) => item.id}
        empty={{ icon: FileText, message: t.speckitNoExports }}
      />
    </section>
  );
}
