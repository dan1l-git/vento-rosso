import type { ReactNode } from 'react';
import { BentoTile } from './BentoTile';

export interface BentoCardConfig {
  id: string;
  title: string;
  expandable: boolean;
  dark?: boolean;
  // A function rather than a plain ReactNode — the tile needs to know
  // whether anything is expanded at all, so on a "clean" grid (nothing
  // expanded) it can render larger, centered text instead of the same size
  // used for a shrunk tile next to an expanded one.
  compactContent: (isAnyExpanded: boolean) => ReactNode;
  expandedContent?: ReactNode;
}

interface Props {
  cards: BentoCardConfig[];
  expandedId: string | null;
  onCardClick: (id: string) => void;
  // Analytics' KPI tiles are tuned for 200px rows; the car catalog needs
  // taller rows for photos to read well, hence this being overridable per
  // grid instance rather than baked in.
  rowHeight?: string;
}

export const BentoGrid = ({ cards, expandedId, onCardClick, rowHeight = '200px' }: Props) => (
  <div className="grid grid-cols-4 grid-flow-row-dense gap-6" style={{ gridAutoRows: rowHeight }}>
    {cards.map((card) => (
      <BentoTile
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
