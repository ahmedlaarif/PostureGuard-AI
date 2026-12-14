import React from 'react';
import { Activity, BarChart3, HeartHandshake, User } from 'lucide-react';

const TABS = [
  { id: 'dashboard', label: 'Dashboard', icon: Activity },
  { id: 'trends', label: 'Tendances', icon: BarChart3 },
  { id: 'exercises', label: 'Exercices', icon: HeartHandshake },
  { id: 'profile', label: 'Profil', icon: User },
];

export default function BottomNav({ activeTab, onChange, hasActiveAlert }) {
  return (
    <nav
      aria-label="Navigation principale"
      className="sticky bottom-0 z-20 flex items-center justify-around border-t border-[#E5E5EA] bg-white/95 px-2 pb-3 pt-2 backdrop-blur-md"
    >
      {TABS.map((tab) => {
        const Icon = tab.icon;
        const isActive = activeTab === tab.id;
        return (
          <button
            key={tab.id}
            type="button"
            onClick={() => onChange(tab.id)}
            className={`relative flex flex-1 flex-col items-center gap-1 rounded-xl py-1 transition-colors ${
              isActive ? 'text-[#007AFF]' : 'text-[#8E8E93] hover:text-[#1C1C1E]'
            }`}
          >
            <div className="relative">
              <Icon className="h-[21px] w-[21px]" strokeWidth={isActive ? 2.3 : 1.9} />
              {tab.id === 'dashboard' && hasActiveAlert && (
                <span className="absolute -right-1 -top-0.5 h-2 w-2 rounded-full bg-[#FF3B30] ring-2 ring-white" />
              )}
            </div>
            <span className={`text-[10px] ${isActive ? 'font-semibold' : 'font-medium'}`}>
              {tab.label}
            </span>
          </button>
        );
      })}
    </nav>
  );
}
