"use client";

// Minimal stroke-based icon set (no icon dependency, no emoji).
type P = { size?: number; className?: string };

function S({ size = 18, className, children }: P & { children: React.ReactNode }) {
  return (
    <svg
      width={size}
      height={size}
      viewBox="0 0 24 24"
      fill="none"
      stroke="currentColor"
      strokeWidth="1.8"
      strokeLinecap="round"
      strokeLinejoin="round"
      className={className}
      aria-hidden="true"
    >
      {children}
    </svg>
  );
}

export const IconOverview = (p: P) => (
  <S {...p}><rect x="3" y="3" width="7" height="7" rx="1" /><rect x="14" y="3" width="7" height="7" rx="1" /><rect x="14" y="14" width="7" height="7" rx="1" /><rect x="3" y="14" width="7" height="7" rx="1" /></S>
);
export const IconMap = (p: P) => (
  <S {...p}><path d="M9 4 3 6v14l6-2 6 2 6-2V4l-6 2-6-2Z" /><path d="M9 4v14" /><path d="M15 6v14" /></S>
);
export const IconBell = (p: P) => (
  <S {...p}><path d="M6 9a6 6 0 0 1 12 0c0 5 2 6 2 6H4s2-1 2-6Z" /><path d="M10 20a2 2 0 0 0 4 0" /></S>
);
export const IconDevices = (p: P) => (
  <S {...p}><rect x="4" y="4" width="16" height="12" rx="2" /><path d="M2 20h20" /><path d="M9 16v4" /><path d="M15 16v4" /></S>
);
export const IconAnalytics = (p: P) => (
  <S {...p}><path d="M3 3v18h18" /><path d="m7 14 3-4 3 3 4-6" /></S>
);
export const IconLogout = (p: P) => (
  <S {...p}><path d="M15 4h3a2 2 0 0 1 2 2v12a2 2 0 0 1-2 2h-3" /><path d="m10 16-4-4 4-4" /><path d="M6 12h12" /></S>
);
export const IconRefresh = (p: P) => (
  <S {...p}><path d="M3 12a9 9 0 0 1 15-6.7L21 8" /><path d="M21 3v5h-5" /><path d="M21 12a9 9 0 0 1-15 6.7L3 16" /><path d="M3 21v-5h5" /></S>
);
export const IconShield = (p: P) => (
  <S {...p}><path d="M12 3 5 6v5c0 4.5 3 7.5 7 9 4-1.5 7-4.5 7-9V6l-7-3Z" /><path d="m9 12 2 2 4-4" /></S>
);
export const IconMenu = (p: P) => (
  <S {...p}><path d="M4 6h16" /><path d="M4 12h16" /><path d="M4 18h16" /></S>
);
export const IconClose = (p: P) => (
  <S {...p}><path d="M6 6l12 12" /><path d="M18 6 6 18" /></S>
);
export const IconCheck = (p: P) => (
  <S {...p}><path d="M20 6 9 17l-5-5" /></S>
);
export const IconEye = (p: P) => (
  <S {...p}><path d="M2 12s3.5-7 10-7 10 7 10 7-3.5 7-10 7-10-7-10-7Z" /><circle cx="12" cy="12" r="3" /></S>
);
export const IconEyeOff = (p: P) => (
  <S {...p}><path d="M3 3l18 18" /><path d="M10.6 6.2A9.7 9.7 0 0 1 12 6c6.5 0 10 6 10 6a17 17 0 0 1-3.2 3.9" /><path d="M6.6 6.6A17 17 0 0 0 2 12s3.5 7 10 7a9.6 9.6 0 0 0 4.4-1" /><path d="M9.9 9.9a3 3 0 0 0 4.2 4.2" /></S>
);
