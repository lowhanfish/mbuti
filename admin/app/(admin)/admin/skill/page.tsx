"use client";

import React from "react";
import { useAuthStore } from "@/store/useAuthStore";
import SkillPanel from "../../_components/skill-panel";

export default function SkillOrganisasiPage() {
  const accessRole = useAuthStore((state) => state.user?.access_role);
  return <SkillPanel roleId={null} canEdit={accessRole === "owner" || accessRole === "admin"} />;
}
