import type { ReactNode } from 'react';
import { KpiCard } from './KpiCard';

export interface BentoCardConfig {
  id: string;
  title: string;
  expandable: boolean;
  dark?: boolean;
  // Функція, а не готовий ReactNode — картці треба знати, чи взагалі щось
  // розгорнуто, щоб на "чистій" сітці (нічого не розгорнуто) показати
  // більший, відцентрований текст, а не той самий розмір, що й у стиснутому
  // сусідньому тайлі поруч з розгорнутою карткою.
  compactContent: (isAnyExpanded: boolean) => ReactNode;
  expandedContent?: ReactNode;
}

interface Props {
  cards: BentoCardConfig[];
  expandedId: string | null;
  onCardClick: (id: string) => void;
}

export const BentoGrid = ({ cards, expandedId, onCardClick }: Props) => (
  <div className="grid grid-cols-4 grid-flow-row-dense auto-rows-[200px] gap-6">
    {cards.map((card) => (
      <KpiCard
        key={card.id}
        title={card.title}
        isExpanded={expandedId === card.id}
        isAnyExpanded={expandedId !== null}
        expandable={card.expandable}
        onClick={() => onCardClick(card.id)}
        compactContent={card.compactContent}
        expandedContent={card.expandedContent}
        dark={card.dark}
      />
    ))}
  </div>
);
