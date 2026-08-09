import { motion, AnimatePresence } from 'framer-motion';
import type { ReactNode } from 'react';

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

// Grid-математика (grid-cols-4, grid-flow-row-dense): нічого не розширено —
// усі col-span-2 row-span-1 (чиста сітка 2x2). Щось розширено: сама картка —
// col-span-2 row-span-2 (2x2-блок), решта — col-span-1 row-span-1 (щільно
// пакуються в лишок простору поруч завдяки dense-режиму).
const gridSpan = (isExpanded: boolean, isAnyExpanded: boolean) => {
  if (isExpanded) return 'col-span-4 sm:col-span-2 row-span-2';
  if (isAnyExpanded) return 'col-span-2 sm:col-span-1 row-span-1';
  return 'col-span-4 sm:col-span-2 row-span-1';
};

export const KpiCard = ({ title, isExpanded, isAnyExpanded, expandable, onClick, compactContent, expandedContent, dark }: Props) => {
  // "Чиста" сітка — нічого ніде не розгорнуто. Тільки тут центруємо текст і
  // даємо йому бути більшим; щойно щось розгортається (сама картка чи сусідня),
  // повертаємось до звичного top-left компонування.
  const isDefaultGrid = !isAnyExpanded;

  return (
    <motion.div
      layout
      transition={{ duration: 0.5, ease: 'easeInOut' }}
      onClick={expandable ? onClick : undefined}
      className={`rounded-xl shadow-sm border p-6 flex flex-col overflow-hidden ${gridSpan(isExpanded, isAnyExpanded)} ${
        dark ? 'bg-zinc-900 text-white border-zinc-800' : 'bg-gray-50 border-gray-200'
      } ${expandable ? 'cursor-pointer hover:border-red-400' : ''} transition-colors`}
    >
      <AnimatePresence mode="wait">
        {isDefaultGrid ? (
          // Заголовок і значення — разом в одному блоці, що центрується і по
          // горизонталі, і по вертикалі всередині тайла (а не заголовок
          // окремо зверху + центрування лише того, що під ним).
          <motion.div
            key="centered"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.2 }}
            className="flex-1 min-h-0 w-full flex flex-col items-center justify-center text-center"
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
            className="flex-1 min-h-0 w-full flex flex-col"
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
