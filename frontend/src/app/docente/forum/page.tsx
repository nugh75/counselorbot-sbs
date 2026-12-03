'use client';

import { TeacherAreaPage } from '@/components/teacher/TeacherAreaPage';
import { ClassForumDirectory } from '@/components/forum/ClassForumDirectory';

export default function TeacherClassForumsPage() {
    return <TeacherAreaPage slug="forum">{() => <ClassForumDirectory variant="teacher" />}</TeacherAreaPage>;
}
