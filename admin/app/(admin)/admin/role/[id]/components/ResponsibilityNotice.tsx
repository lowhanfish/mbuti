"use client";

import React, { useState } from "react";
import { Button, Modal } from "../../../../_components/ui";
import { useAcceptResponsibility, useResponseResponsibility } from "../../../pengaturan/akuntabilitas/hooks/crud";

/** Peringatan tanggung jawab di awal pemakaian role: hanya untuk penanggung jawabnya, sekali per versi teks. */
export default function ResponsibilityNotice({ roleId }: { roleId: string }) {
  const { Responsibility } = useResponseResponsibility(roleId);
  const accept = useAcceptResponsibility(roleId);
  const [closed, setClosed] = useState(false);
  const open = Boolean(Responsibility?.required && !Responsibility.accepted && !closed);
  if (!Responsibility) return null;

  return (
    <Modal
      isOpen={open}
      onClose={() => setClosed(true)}
      title={`Tanggung jawab atas role ${Responsibility.role_name}`}
      description="Baca dulu sebelum memakai role ini."
      maxWidth="md"
      footer={
        <>
          <Button variant="ghost" onClick={() => setClosed(true)}>
            Nanti
          </Button>
          <Button loading={accept.isPending} onClick={() => accept.mutate()}>
            Saya mengerti dan menerima
          </Button>
        </>
      }
    >
      <p className="text-sm leading-relaxed text-ink">{Responsibility.text}</p>
    </Modal>
  );
}
