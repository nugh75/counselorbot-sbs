'use client';

import { PersonalAreaHeader } from '@/components/profile/PersonalAreaHeader';
import { ClassContentGate } from '@/components/profile/ClassContentGate';
import { ClassForumDirectory } from '@/components/forum/ClassForumDirectory';

export default function StudentClassForumsPage() {
    return <div className="min-h-screen bg-surface-sunken"><section className="page-narrow space-y-8 px-4 py-8"><ClassContentGate><PersonalAreaHeader slug="forum" /><ClassForumDirectory variant="student" /></ClassContentGate></section></div>;
}
