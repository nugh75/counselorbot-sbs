export interface StudentGroup {
    id: number;
    code: string;
    name: string;
    school: string | null;
    school_level: string | null;
    institution_id: number | null;
    institution_name?: string | null;
    description: string | null;
    methodologies: string | null;
    context_visible_to_students: boolean;
    image_url?: string | null;
    owner_username: string;
    is_active: boolean;
    members_count: number;
    shares_count?: number;
    my_role?: 'owner' | 'co_teacher' | 'tutor' | null;
    created_at: string | null;
}

export type ClassGroup = StudentGroup;

export interface ClassOverviewRole {
    isTutor: boolean;
    canManage: boolean;
}

// Tutor is read-only everywhere; only the owner (or an admin) manages the class
// and its people. Co-teachers keep their other teaching rights but not these.
export function classOverviewRole(myRole: StudentGroup['my_role'], isAdmin: boolean): ClassOverviewRole {
    const isTutor = myRole === 'tutor';
    return { isTutor, canManage: !isTutor && (myRole === 'owner' || isAdmin) };
}

export function parseClassGroups(payload: unknown): StudentGroup[] {
    if (!Array.isArray(payload)) throw new Error('invalid groups');
    return payload as StudentGroup[];
}
