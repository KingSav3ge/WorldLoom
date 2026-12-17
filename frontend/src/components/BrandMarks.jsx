// Brand images (F-45, F-46): square sources shown at fixed square sizes so they never stretch.
export const WorldLoomIcon = ({ size = 20, testid, className = "" }) => (
  <img src={size > 48 ? "/worldloom-icon-192.png" : "/worldloom-icon-96.png"} alt="WorldLoom" width={size} height={size}
    style={{ width: size, height: size }} className={`shrink-0 object-contain ${className}`} data-testid={testid} />
);

export const StudioLogo = ({ size = 24, testid, className = "" }) => (
  <img src={size > 64 ? "/tidemarch-studios-logo-256.png" : "/tidemarch-studios-logo-96.png"} alt="T!DEMarch Studios" width={size} height={size}
    style={{ width: size, height: size }} className={`shrink-0 rounded-full object-cover ${className}`} data-testid={testid} />
);
