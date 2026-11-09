import type { Study } from './types';

/** The server supplies explicit standard grants independently of general record access. */
export function canEditStandard(study: Study, standardId: string, record?: {permissions?: {write?: boolean}}): boolean {
  return Boolean(study.permissions?.write && study.permissions.editable_standard_ids?.includes(standardId) && record?.permissions?.write !== false);
}

export function canEditRecord(scope: Study, record?: {id?: string; permissions?: unknown; source_record?: unknown}): boolean {
  const permissions = record?.permissions as {write?: boolean} | undefined;
  return Boolean(scope.permissions?.write && !record?.source_record && permissions?.write !== false);
}
