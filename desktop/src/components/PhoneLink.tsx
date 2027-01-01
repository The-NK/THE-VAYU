import qrcode from "qrcode-generator";
import { useEffect, useMemo, useState } from "react";
import { vayuApi } from "../api/client";
import { fillCopy, type Copy } from "../i18n";

const MARGIN = 4;

function QrCode({ value, label }: { value: string; label: string }) {
  const { size, path } = useMemo(() => {
    const code = qrcode(0, "M");
    code.addData(value);
    code.make();
    const count = code.getModuleCount();
    let path = "";
    for (let row = 0; row < count; row++)
      for (let col = 0; col < count; col++)
        if (code.isDark(row, col)) path += `M${col + MARGIN} ${row + MARGIN}h1v1h-1z`;
    return { size: count + MARGIN * 2, path };
  }, [value]);
  return (
    <svg
      className="pair-qr"
      viewBox={`0 0 ${size} ${size}`}
      role="img"
      aria-label={label}
      shapeRendering="crispEdges"
    >
      <rect width={size} height={size} fill="#fff" />
      <path d={path} fill="#000" />
    </svg>
  );
}

/** Shows a phone where this engine is. The one-time code is never in the QR code. */
export function PhoneLink({ copy, onNotice }: { copy: Copy; onNotice: (text: string) => void }) {
  const [info, setInfo] = useState<{ address: string | null; link: string | null } | null>(null);
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    let live = true;
    vayuApi
      .getPairingLink()
      .then((next) => {
        if (!live) return;
        setInfo(next);
        setFailed(false);
      })
      .catch(() => live && setFailed(true));
    return () => {
      live = false;
    };
  }, []);
  if (!info && !failed) return null;
  if (failed || !info?.link)
    return (
      <p className="vayu-muted" role="status">
        {failed ? copy.phoneStatusUnavailable : copy.phonesCantReach}
      </p>
    );
  if (!info?.link) return null;
  const link = info.link;
  return (
    <div className="pair-phone">
      <QrCode value={link} label={copy.pairingQr} />
      <div>
        <strong>{copy.pairAPhone}</strong>
        <ol>
          <li>{copy.phoneStepNetwork}</li>
          <li>{copy.phoneStepScan}</li>
          <li>{fillCopy(copy.phoneStepCode, { address: info.address ?? "" })}</li>
        </ol>
        <button
          type="button"
          onClick={() =>
            void navigator.clipboard.writeText(link).then(
              () => onNotice(copy.pairingLinkCopied),
              () => onNotice(copy.couldntCopyLink),
            )
          }
        >
          {copy.copyLink}
        </button>
      </div>
    </div>
  );
}
