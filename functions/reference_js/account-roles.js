export class AccountRoleError extends Error {
  constructor(code, message) { super(message); this.code = code; }
}
const clientRoles = ['broker', 'owner', 'tenant'];
const requireValue = (condition, message, code = 'failed-precondition') => {
  if (!condition) throw new AccountRoleError(code, message);
};
export function createAccountRoleService({ auth, store, now = Date.now }) {
  async function profile(transaction) {
    requireValue(auth?.uid, 'Log in again.', 'unauthenticated');
    const current = await transaction.get(`users/${auth.uid}`);
    requireValue(current && current.paused !== true, 'This account is unavailable.', 'permission-denied');
    requireValue(!current.roles?.includes('admin'), 'Use the team login for this account.', 'permission-denied');
    return current;
  }
  function route(current, role) {
    return role === 'broker' ? current.approvalStatus === 'approved' ? '/broker' : '/broker/approval' : `/${role}`;
  }
  // Rental Desk access: an approved broker account, or a verified phone/email on the allowlist
  // (collection brokerDeskAllowlist, document id = 10-digit phone or lower-case email, managed by TrustKeyper staff).
  async function deskAccess(transaction, current) {
    if (current.approvalStatus === 'approved') return true;
    const keys = [];
    const phone = String(auth?.token?.phone_number ?? '').replace(/\D/g, '').slice(-10);
    if (/^[6-9]\d{9}$/.test(phone)) keys.push(phone);
    const email = String(auth?.token?.email ?? '').trim().toLowerCase();
    if (email && auth?.token?.email_verified === true) keys.push(email);
    for (const key of keys) {
      const entry = await transaction.get(`brokerDeskAllowlist/${key}`);
      if (entry?.status === 'approved') return true;
    }
    return false;
  }
  return {
    async read() {
      return store.transaction(async transaction => {
        const current = await profile(transaction);
        return { displayName: current.displayName ?? '', roles: clientRoles.filter(role => current.roles?.includes(role)),
          brokerApproved: current.approvalStatus === 'approved', deskAccess: await deskAccess(transaction, current) };
      });
    },
    async select(input) {
      requireValue(clientRoles.includes(input.role), 'Choose your role.', 'invalid-argument');
      return store.transaction(async transaction => {
        const current = await profile(transaction);
        requireValue(current.roles?.includes(input.role), 'This role is not linked to your account.', 'permission-denied');
        return { role: input.role, route: route(current, input.role), deskAccess: input.role === 'broker' && await deskAccess(transaction, current) };
      });
    },
    async add(input) {
      requireValue(clientRoles.includes(input.role), 'Choose a customer role, not a team role.', 'invalid-argument');
      return store.transaction(async transaction => {
        const current = await profile(transaction);
        if (!current.roles?.includes(input.role)) {
          const roles = [...new Set([...(current.roles ?? []), input.role])];
          requireValue(roles.every(role => clientRoles.includes(role)), 'The role profile needs team review.');
          transaction.update(`users/${auth.uid}`, { roles, updatedAtMs: now(),
            ...(input.role === 'broker' && current.approvalStatus !== 'approved' ? { approvalStatus: 'pending' } : {}) });
          transaction.set(`users/${auth.uid}/roleEvents/${input.role}`, { action: 'customer_role_added', role: input.role,
            actorUid: auth.uid, createdAtMs: now(), grantsHomeAccess: false });
        }
        return { role: input.role, route: route(current, input.role) };
      });
    },
  };
}
