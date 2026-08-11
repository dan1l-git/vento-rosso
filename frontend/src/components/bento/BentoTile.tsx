import { motion, AnimatePresence } from 'framer-motion';
import type { ReactNode } from 'react';
import { RedWindOverlay } from '../RedWindOverlay';

interface Props {
  title: string;
  isExpanded: boolean;
  isAnyExpanded: boolean;
  expandable: boolean;
  onClick: () => void;
  compactContent: (isAnyExpanded: boolean) => ReactNode;
  expandedContent?: ReactNode;
  dark?: boolean;
}

// Grid math (grid-cols-4, grid-flow-row-dense): nothing expanded — all tiles
// are col-span-2 row-span-1 (a clean 2x2 grid). Something expanded — that
// tile becomes col-span-2 row-span-2 (a 2x2 block), the rest shrink to
// col-span-1 row-span-1 (dense mode packs them tightly into the remaining space).
const gridSpan = (isExpanded: boolean, isAnyExpanded: boolean) => {
  if (isExpanded) return 'col-span-4 sm:col-span-2 row-span-2';
  if (isAnyExpanded) return 'col-span-2 sm:col-span-1 row-span-1';
  return 'col-span-4 sm:col-span-2 row-span-1';
};

export const BentoTile = ({ title, isExpanded, isAnyExpanded, expandable, onClick, compactContent, expandedContent, dark }: Props) => {
  // "Clean" grid — nothing expanded anywhere. Only here do we center the text
  // and let it be larger; as soon as anything expands (this tile or a
  // neighbor), we fall back to the usual top-left layout.
  const isDefaultGrid = !isAnyExpanded;

  return (
    <motion.div
      layout
      transition={{ duration: 0.5, ease: 'easeInOut' }}
      onClick={expandable ? onClick : undefined}
      className={`group relative rounded-xl shadow-sm border p-6 flex flex-col overflow-hidden ${gridSpan(isExpanded, isAnyExpanded)} ${
        dark ? 'bg-zinc-900 text-white border-zinc-800' : 'bg-gray-50 border-gray-200'
      } ${expandable ? 'cursor-pointer hover:border-red-400' : ''} transition-colors`}
    >
      {/* Wind glow only while collapsed — an expanded tile shows a chart, not the tint */}
      {dark && !isExpanded && <RedWindOverlay />}
      <AnimatePresence mode="wait">
        {isDefaultGrid ? (
          // Title and value live together in one block that's centered both
          // horizontally and vertically within the tile (not a separate
          // title above with only the content below it centered).
          <motion.div
            key="centered"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="relative z-10 flex-1 min-h-0 w-full flex flex-col items-center justify-center text-center"
          >
            <h3 className={`font-medium shrink-0 text-sm mb-2 ${dark ? 'text-gray-400' : 'text-gray-500'}`}>{title}</h3>
            <div className="w-full flex-1 min-h-0 flex items-center justify-center">
              {compactContent(false)}
            </div>
          </motion.div>
        ) : (
          <motion.div
            key="normal"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="relative z-10 flex-1 min-h-0 w-full flex flex-col"
          >
            <h3 className={`font-medium shrink-0 ${dark ? 'text-gray-400' : 'text-gray-500'} ${isExpanded ? 'mb-1' : 'text-xs mb-1'}`}>
              {title}
            </h3>

            <div className="flex-1 min-h-0 relative w-full">
              <AnimatePresence mode="wait">
                {isExpanded && expandedContent ? (
                  <motion.div
                    key="expanded"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.25, delay: 0.15 }}
                    className="h-full w-full"
                  >
                    {expandedContent}
                  </motion.div>
                ) : (
                  <motion.div
                    key="compact"
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.2 }}
                    className="h-full w-full"
                  >
                    {compactContent(true)}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
};
