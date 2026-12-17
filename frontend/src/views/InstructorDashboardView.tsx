import React, { useState, useEffect, useMemo } from 'react';
import { 
  ShieldCheck, 
  Users, 
  Award, 
  AlertTriangle, 
  CheckCircle2, 
  RefreshCw,
  PlusCircle,
  BookOpen,
  Trash2,
  FolderPlus,
  Hash,
  School,
  FileCode,
  ChevronDown,
  ChevronUp,
  GraduationCap,
  MessageSquarePlus,
  Send,
  X,
} from 'lucide-react';
import { 
  CodingSession, 
  InstructorOverview, 
  Assignment, 
  VivaQuestion, 
  CodeSubmission, 
  ComprehensionReport,
  Classroom,
  AuthUser,
  ProcessFeatures,
} from '../types';
import { api } from '../services/api';
import { ProcessTimeline } from '../components/ProcessTimeline';
import { ComprehensionReportTemplate } from '../components/ComprehensionReportTemplate';

interface InstructorDashboardViewProps {
  onSelectSession: (session: CodingSession) => void;
  currentUser?: AuthUser | null;
}

export const InstructorDashboardView: React.FC<InstructorDashboardViewProps> = ({
  onSelectSession,
  currentUser,
}) => {
  const [activeTab, setActiveTab] = useState<'reports' | 'authoring'>(() => {
    const saved = localStorage.getItem('deepmisconception_instructor_tab');
    return saved === 'authoring' ? 'authoring' : 'reports';
  });

  useEffect(() => {
    localStorage.setItem('deepmisconception_instructor_tab', activeTab);
  }, [activeTab]);
  const [overview, setOverview] = useState<InstructorOverview | null>(null);
  const [sessions, setSessions] = useState<CodingSession[]>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [classrooms, setClassrooms] = useState<Classroom[]>([]);
  const [selectedClassroomId, setSelectedClassroomId] = useState<string>('all');
  const [isLoading, setIsLoading] = useState(false);

  // Detailed Student Report Modal State
  const [inspectingSession, setInspectingSession] = useState<CodingSession | null>(null);
  const [studentReport, setStudentReport] = useState<ComprehensionReport | null>(null);
  const [studentQuestions, setStudentQuestions] = useState<VivaQuestion[]>([]);
  const [studentSubmissions, setStudentSubmissions] = useState<CodeSubmission[]>([]);
  const [studentFeatures, setStudentFeatures] = useState<ProcessFeatures | null>(null);
  const [isLoadingReport, setIsLoadingReport] = useState(false);

  // Annotation Form State
  const reviewerName = currentUser?.name || 'Instructor';
  const [assignedLabel, setAssignedLabel] = useState('Understood');
  const [agreeWithAi, setAgreeWithAi] = useState(true);
  const [feedbackNotes, setFeedbackNotes] = useState('');
  const [isSubmittingReview, setIsSubmittingReview] = useState(false);
  const [reviewSuccess, setReviewSuccess] = useState(false);

  // New Assignment Creation Form State
  const [newTitle, setNewTitle] = useState('');
  const [newDescription, setNewDescription] = useState('');
  const [newStarterCode, setNewStarterCode] = useState('def solution():\n    pass\n');
  const [newDifficulty, setNewDifficulty] = useState<'easy' | 'medium' | 'hard'>('medium');
  const [newTags, setNewTags] = useState('loops, conditions, recursion');
  const [newSampleInput, setNewSampleInput] = useState('');
  const [newSampleOutput, setNewSampleOutput] = useState('');
  const [targetClassroomId, setTargetClassroomId] = useState<string>('');
  const [isCreatingAssignment, setIsCreatingAssignment] = useState(false);
  const [assignmentSuccess, setAssignmentSuccess] = useState(false);

  // New Classroom Modal / Card State
  const [showCreateClassModal, setShowCreateClassModal] = useState(false);
  const [newClassName, setNewClassName] = useState('');
  const [newClassCode, setNewClassCode] = useState('');
  const [newClassDesc, setNewClassDesc] = useState('');
  const [classCreateError, setClassCreateError] = useState<string | null>(null);
  const [isCreatingClass, setIsCreatingClass] = useState(false);

  // Group sessions by unique student
  const [collapsedStudents, setCollapsedStudents] = useState<Record<string, boolean>>({});

  // Teacher Ask Viva Question Modal State
  const [askQuestionSession, setAskQuestionSession] = useState<CodingSession | null>(null);
  const [teacherQuestionText, setTeacherQuestionText] = useState('');
  const [teacherQuestionConcept, setTeacherQuestionConcept] = useState('Instructor Follow-up');
  const [teacherExpectedReasoning, setTeacherExpectedReasoning] = useState('');
  const [sessionVivaQuestions, setSessionVivaQuestions] = useState<VivaQuestion[]>([]);
  const [isLoadingVivaQs, setIsLoadingVivaQs] = useState(false);
  const [isSendingTeacherQ, setIsSendingTeacherQ] = useState(false);
  const [teacherQSuccess, setTeacherQSuccess] = useState(false);
  const [teacherQError, setTeacherQError] = useState<string | null>(null);

  const handleOpenAskQuestion = async (session: CodingSession) => {
    setAskQuestionSession(session);
    setTeacherQuestionText('');
    setTeacherQuestionConcept('Instructor Follow-up');
    setTeacherExpectedReasoning('');
    setTeacherQSuccess(false);
    setTeacherQError(null);
    setIsLoadingVivaQs(true);
    try {
      const qs = await api.getTeacherQuestionsBySession(session.id);
      setSessionVivaQuestions(qs);
    } catch {
      setSessionVivaQuestions([]);
    } finally {
      setIsLoadingVivaQs(false);
    }
  };

  const handleSendTeacherQuestion = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!askQuestionSession || !teacherQuestionText.trim() || isSendingTeacherQ) return;
    setIsSendingTeacherQ(true);
    setTeacherQError(null);
    setTeacherQSuccess(false);
    try {
      const created = await api.createTeacherVivaQuestion({
        session_id: askQuestionSession.id,
        question_text: teacherQuestionText.trim(),
        concept: teacherQuestionConcept.trim() || 'Instructor Follow-up',
        expected_reasoning: teacherExpectedReasoning.trim() || undefined,
        teacher_name: currentUser?.name,
      });
      setSessionVivaQuestions((prev) => [...prev, created]);
      setTeacherQuestionText('');
      setTeacherExpectedReasoning('');
      setTeacherQSuccess(true);
      fetchData();
    } catch (err: any) {
      setTeacherQError(err.message || 'Failed to send viva question.');
    } finally {
      setIsSendingTeacherQ(false);
    }
  };

  const toggleStudentCollapse = (key: string) => {
    setCollapsedStudents((prev) => ({
      ...prev,
      [key]: !prev[key],
    }));
  };

  const studentGroups = useMemo(() => {
    const map: Record<string, {
      studentKey: string;
      studentId: string;
      studentName: string;
      classroomName: string;
      sessions: CodingSession[];
      stats: {
        total: number;
        understood: number;
        partial: number;
        misconceptions: number;
        pending: number;
      };
    }> = {};

    sessions.forEach((s) => {
      const key = s.student_id || s.student_name || 'unknown';
      if (!map[key]) {
        map[key] = {
          studentKey: key,
          studentId: s.student_id || 'N/A',
          studentName: s.student_name || 'Anonymous Student',
          classroomName: s.classroom_name || 'Classroom Cohort',
          sessions: [],
          stats: {
            total: 0,
            understood: 0,
            partial: 0,
            misconceptions: 0,
            pending: 0,
          },
        };
      }
      map[key].sessions.push(s);
      map[key].stats.total += 1;
      if (s.latest_verdict === 'Understood') {
        map[key].stats.understood += 1;
      } else if (s.latest_verdict === 'Partial Understanding') {
        map[key].stats.partial += 1;
      } else if (s.latest_verdict === 'Possible Misconception') {
        map[key].stats.misconceptions += 1;
      } else {
        map[key].stats.pending += 1;
      }
    });

    return Object.values(map);
  }, [sessions]);

  const fetchData = async () => {
    setIsLoading(true);
    try {
      const classFilter = selectedClassroomId === 'all' ? undefined : selectedClassroomId;
      const [ovData, sessData, assignData, classList] = await Promise.allSettled([
        api.getInstructorOverview({ classroom_id: classFilter, teacher_id: currentUser?.id }),
        api.listSessions({ classroom_id: classFilter, teacher_id: currentUser?.id }),
        api.listAssignments({
          classroomId: classFilter,
          teacherId: currentUser?.id,
          createdBy: currentUser?.name,
        }),
        api.listClassrooms(currentUser?.id),
      ]);

      if (ovData.status === 'fulfilled') setOverview(ovData.value);
      if (sessData.status === 'fulfilled') setSessions(sessData.value);
      if (assignData.status === 'fulfilled') setAssignments(assignData.value);
      if (classList.status === 'fulfilled') {
        setClassrooms(classList.value);
        if (classList.value.length > 0 && !targetClassroomId) {
          setTargetClassroomId(classList.value[0].id);
        }
      }
    } catch (err) {
      console.error('Failed to load instructor metrics', err);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [selectedClassroomId]);

  const handleInspectStudentReport = async (session: CodingSession) => {
    setInspectingSession(session);
    setIsLoadingReport(true);
    setReviewSuccess(false);
    setAssignedLabel(session.latest_verdict || 'Understood');
    setFeedbackNotes('');

    try {
      const [repData, qData, subData, featData] = await Promise.allSettled([
        api.getSessionReport(session.id),
        api.getVivaQuestions(session.id),
        api.getSessionSubmissions(session.id),
        api.getProcessFeatures(session.id),
      ]);

      if (repData.status === 'fulfilled') setStudentReport(repData.value);
      if (qData.status === 'fulfilled') setStudentQuestions(qData.value);
      if (subData.status === 'fulfilled') setStudentSubmissions(subData.value);
      if (featData.status === 'fulfilled') setStudentFeatures(featData.value);
    } catch (err) {
      console.error('Failed to load student report details', err);
    } finally {
      setIsLoadingReport(false);
    }
  };

  const handleSubmitInstructorReview = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!inspectingSession) return;

    setIsSubmittingReview(true);
    try {
      await api.submitInstructorReview({
        session_id: inspectingSession.id,
        reviewer_name: reviewerName,
        review_type: 'comprehensive_audit',
        assigned_label: assignedLabel,
        agree_with_ai: agreeWithAi,
        feedback_notes: feedbackNotes.trim() || 'Reviewed by instructor',
      });
      setReviewSuccess(true);
      setTimeout(() => {
        setInspectingSession(null);
        fetchData();
      }, 1500);
    } catch (err) {
      console.error('Failed to save instructor review', err);
    } finally {
      setIsSubmittingReview(false);
    }
  };

  const handleCreateAssignment = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newTitle.trim() || !newDescription.trim()) return;

    setIsCreatingAssignment(true);
    try {
      const tags = newTags.split(',').map((t) => t.trim()).filter(Boolean);
      const chosenClass = classrooms.find((c) => c.id === targetClassroomId);

      await api.createAssignment({
        title: newTitle.trim(),
        description: newDescription.trim(),
        starter_code: newStarterCode || 'def solution():\n    pass\n',
        difficulty: newDifficulty,
        concept_tags: tags,
        created_by: reviewerName,
        teacher_id: currentUser?.id,
        classroom_id: chosenClass ? chosenClass.id : null,
        classroom_name: chosenClass ? chosenClass.name : null,
        sample_input: newSampleInput.trim() || undefined,
        sample_output: newSampleOutput.trim() || undefined,
      });

      setAssignmentSuccess(true);
      setNewTitle('');
      setNewDescription('');
      setNewStarterCode('def solution():\n    pass\n');
      setNewSampleInput('');
      setNewSampleOutput('');
      const classFilter = selectedClassroomId === 'all' ? undefined : selectedClassroomId;
      const updated = await api.listAssignments({
        classroomId: classFilter,
        teacherId: currentUser?.id,
        createdBy: currentUser?.name,
      });
      setAssignments(updated);
      setTimeout(() => setAssignmentSuccess(false), 2000);
    } catch (err) {
      console.error('Failed to create assignment', err);
    } finally {
      setIsCreatingAssignment(false);
    }
  };

  const handleCreateNewClassroom = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!newClassName.trim() || !newClassCode.trim()) return;

    setIsCreatingClass(true);
    setClassCreateError(null);
    try {
      const created = await api.createClassroom({
        name: newClassName.trim(),
        code: newClassCode.trim(),
        teacher_id: currentUser?.id || 'FAC-CS-804',
        teacher_name: reviewerName,
        department: currentUser?.department || 'Computer Science & Engineering',
        description: newClassDesc.trim() || undefined,
      });
      setClassrooms((prev) => [...prev, created]);
      setTargetClassroomId(created.id);
      setShowCreateClassModal(false);
      setNewClassName('');
      setNewClassCode('');
      setNewClassDesc('');
    } catch (err: any) {
      setClassCreateError(err.message || 'Failed to create classroom group');
    } finally {
      setIsCreatingClass(false);
    }
  };

  const handleDeleteAssignment = async (id: string) => {
    if (!window.confirm('Delete this coding assignment?')) return;
    try {
      await api.deleteAssignment(id);
      setAssignments((prev) => prev.filter((a) => a.id !== id));
    } catch (err) {
      console.error('Failed to delete assignment', err);
    }
  };

  return (
    <div className="max-w-7xl mx-auto space-y-8 px-4 sm:px-6 py-6">
      {/* Top Header */}
      <div className="flex flex-wrap items-center justify-between gap-4 bg-white border border-slate-200 p-6 rounded-2xl shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-xs font-mono px-2.5 py-0.5 rounded-full bg-indigo-50 text-indigo-700 border border-indigo-200 font-bold uppercase">
              Instructor Studio & Portal
            </span>
            <span className="text-xs text-slate-500 font-mono">Supervisor: {reviewerName}</span>
          </div>
          <h2 className="text-2xl font-black text-slate-900 mt-1">Academic Supervision Dashboard</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Supervise designated student groups, publish targeted coding questions, and review comprehension reports.
          </p>
        </div>

        {/* View Switcher: Reports vs Authoring */}
        <div className="flex items-center gap-2 bg-slate-100 p-1.5 rounded-xl border border-slate-200 text-xs">
          <button
            onClick={() => setActiveTab('reports')}
            className={`px-3.5 py-2 rounded-lg font-bold transition-all flex items-center gap-1.5 ${
              activeTab === 'reports'
                ? 'bg-white text-indigo-800 shadow-sm border border-slate-200'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <BookOpen className="w-4 h-4" />
            <span>Student Reports ({sessions.length})</span>
          </button>

          <button
            onClick={() => setActiveTab('authoring')}
            className={`px-3.5 py-2 rounded-lg font-bold transition-all flex items-center gap-1.5 ${
              activeTab === 'authoring'
                ? 'bg-white text-indigo-800 shadow-sm border border-slate-200'
                : 'text-slate-600 hover:text-slate-900'
            }`}
          >
            <PlusCircle className="w-4 h-4" />
            <span>My Published Questions ({assignments.length})</span>
          </button>

          <button
            onClick={fetchData}
            disabled={isLoading}
            className="p-2 text-slate-500 hover:text-slate-800 transition-colors"
            title="Refresh"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          </button>
        </div>
      </div>

      {activeTab === 'reports' && (
        <div className="space-y-6">
          {/* Group Selector / Filter Bar */}
          <div className="bg-white border border-slate-200 p-4 rounded-2xl shadow-sm flex flex-wrap items-center justify-between gap-4">
            <div className="flex items-center gap-3">
              <span className="text-xs font-mono font-bold uppercase text-slate-500 flex items-center gap-1.5">
                <Users className="w-4 h-4 text-indigo-600" />
                <span>Filter by Student Group:</span>
              </span>
              <select
                value={selectedClassroomId}
                onChange={(e) => setSelectedClassroomId(e.target.value)}
                className="bg-slate-50 border border-slate-300 rounded-xl px-3 py-1.5 text-xs font-bold text-slate-800 focus:outline-none focus:ring-2 focus:ring-indigo-500"
              >
                <option value="all">All Guided Groups ({classrooms.length} groups)</option>
                {classrooms.map((c) => (
                  <option key={c.id} value={c.id}>
                    {c.code} — {c.name}
                  </option>
                ))}
              </select>
            </div>

            <div className="text-xs text-slate-500 font-mono">
              Showing reports for: <strong className="text-slate-800">{selectedClassroomId === 'all' ? 'All Guided Groups' : classrooms.find((c) => c.id === selectedClassroomId)?.name}</strong>
            </div>
          </div>



          {/* Clubbed Student Groups View */}
          <div className="space-y-4">
            <div className="flex items-center justify-between px-1">
              <h3 className="text-sm font-bold text-slate-900 uppercase tracking-wider flex items-center gap-2">
                <Users className="w-4 h-4 text-indigo-600" />
                Student Comprehension Records & Reports
              </h3>
              <div className="flex items-center gap-2 text-xs text-slate-500 font-mono">
                <span className="font-semibold text-slate-700">{studentGroups.length}</span> students enrolled •
                <span className="font-semibold text-slate-700">{sessions.length}</span> problem sessions recorded
              </div>
            </div>

            {studentGroups.length === 0 ? (
              <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center text-slate-400 italic shadow-sm">
                No student sessions recorded yet for this group. Students can join using the class code and submit code.
              </div>
            ) : (
              studentGroups.map((group) => {
                const isCollapsed = collapsedStudents[group.studentKey] === true;
                return (
                  <div
                    key={group.studentKey}
                    className="bg-white border border-slate-200 rounded-2xl overflow-hidden shadow-sm transition-all"
                  >
                    {/* Student Header Card */}
                    <div
                      onClick={() => toggleStudentCollapse(group.studentKey)}
                      className="p-4 bg-gradient-to-r from-slate-50 via-white to-indigo-50/20 hover:bg-slate-50/80 cursor-pointer flex flex-wrap items-center justify-between gap-4 border-b border-slate-200 transition-colors select-none"
                    >
                      <div className="flex items-center gap-3.5">
                        <div className="w-10 h-10 rounded-full bg-indigo-600 text-white flex items-center justify-center font-bold text-sm shadow-sm ring-2 ring-indigo-100">
                          {group.studentName.slice(0, 2).toUpperCase()}
                        </div>
                        <div>
                          <div className="flex items-center gap-2 flex-wrap">
                            <span className="font-bold text-slate-900 text-base">{group.studentName}</span>
                            <span className="px-2 py-0.5 rounded bg-slate-100 text-slate-700 font-mono text-[11px] font-bold border border-slate-200">
                              {group.studentId}
                            </span>
                            <span className="px-2 py-0.5 rounded bg-sky-50 text-sky-800 border border-sky-200 text-[10px] font-bold">
                              {group.classroomName}
                            </span>
                          </div>
                          <div className="text-xs text-slate-500 mt-1 flex items-center gap-3">
                            <span className="flex items-center gap-1 font-medium">
                              <BookOpen className="w-3.5 h-3.5 text-slate-400" />
                              {group.sessions.length} Problem{group.sessions.length !== 1 ? 's' : ''} Attempted
                            </span>
                          </div>
                        </div>
                      </div>

                      {/* Verdict Badges & Collapse Toggle */}
                      <div className="flex items-center gap-2 flex-wrap">
                        {group.stats.understood > 0 && (
                          <span className="px-2.5 py-1 rounded-full bg-emerald-50 text-emerald-800 border border-emerald-300 text-[11px] font-bold flex items-center gap-1 shadow-xs">
                            <CheckCircle2 className="w-3 h-3 text-emerald-600" />
                            {group.stats.understood} Understood
                          </span>
                        )}
                        {group.stats.partial > 0 && (
                          <span className="px-2.5 py-1 rounded-full bg-amber-50 text-amber-800 border border-amber-300 text-[11px] font-bold shadow-xs">
                            {group.stats.partial} Partial Understanding
                          </span>
                        )}
                        {group.stats.misconceptions > 0 && (
                          <span className="px-2.5 py-1 rounded-full bg-rose-50 text-rose-800 border border-rose-300 text-[11px] font-bold flex items-center gap-1 shadow-xs">
                            <AlertTriangle className="w-3 h-3 text-rose-600" />
                            {group.stats.misconceptions} Misconception{group.stats.misconceptions > 1 ? 's' : ''}
                          </span>
                        )}
                        {group.stats.pending > 0 && (
                          <span className="px-2.5 py-1 rounded-full bg-slate-100 text-slate-700 border border-slate-300 text-[11px] font-medium shadow-xs">
                            {group.stats.pending} Pending Viva
                          </span>
                        )}
                        <div className="p-1 rounded-lg text-slate-400 hover:text-slate-600 hover:bg-slate-100 ml-1 transition-colors">
                          {isCollapsed ? (
                            <ChevronDown className="w-5 h-5" />
                          ) : (
                            <ChevronUp className="w-5 h-5" />
                          )}
                        </div>
                      </div>
                    </div>

                    {/* Problems Table Under This Student */}
                    {!isCollapsed && (
                      <div className="overflow-x-auto">
                        <table className="w-full text-left text-xs">
                          <thead className="bg-slate-50/70 text-slate-500 font-mono uppercase text-[10px] border-b border-slate-200">
                            <tr>
                              <th className="py-3 px-4 font-semibold">Problem Task</th>
                              <th className="py-3 px-4 font-semibold">Submissions</th>
                              <th className="py-3 px-4 font-semibold">Viva Qs</th>
                              <th className="py-3 px-4 font-semibold">Diagnosis Verdict</th>
                              <th className="py-3 px-4 font-semibold">Status</th>
                              <th className="py-3 px-4 text-right font-semibold">Actions</th>
                            </tr>
                          </thead>
                          <tbody className="divide-y divide-slate-100 text-slate-700">
                            {group.sessions.map((s) => (
                              <tr key={s.id} className="hover:bg-slate-50/80 transition-colors">
                                <td className="py-3.5 px-4 font-medium text-slate-900">
                                  <div className="flex items-center gap-2">
                                    <FileCode className="w-4 h-4 text-indigo-500 shrink-0" />
                                    <span className="font-semibold text-slate-800">{s.title}</span>
                                  </div>
                                </td>
                                <td className="py-3.5 px-4 font-mono font-bold text-slate-700">{s.submission_count || 0}</td>
                                <td className="py-3.5 px-4 font-mono font-bold text-slate-700">{s.question_count || 0}</td>
                                <td className="py-3.5 px-4">
                                  {s.latest_verdict ? (
                                    <span className={`inline-flex px-2.5 py-0.5 rounded-full text-[10px] font-bold ${
                                      s.latest_verdict === 'Understood'
                                        ? 'bg-emerald-50 text-emerald-800 border border-emerald-300'
                                        : s.latest_verdict === 'Partial Understanding'
                                        ? 'bg-amber-50 text-amber-800 border border-amber-300'
                                        : (s.latest_verdict === 'Insufficient Evidence' || s.latest_verdict === 'Pending / Insufficient Evidence')
                                        ? 'bg-slate-100 text-slate-800 border border-slate-300'
                                        : 'bg-rose-50 text-rose-800 border border-rose-300'
                                    }`}>
                                      {s.latest_verdict}
                                    </span>
                                  ) : (
                                    <span className="text-slate-400 italic">Pending Viva</span>
                                  )}
                                </td>
                                <td className="py-3.5 px-4 font-mono capitalize">
                                  <span className={`px-2.5 py-0.5 rounded-full text-[10px] font-bold border ${
                                    s.status === 'completed'
                                      ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
                                      : s.status === 'reviewed'
                                      ? 'bg-indigo-50 text-indigo-800 border-indigo-200'
                                      : 'bg-amber-50 text-amber-800 border-amber-300'
                                  }`}>
                                    {s.status}
                                  </span>
                                </td>
                                <td className="py-3.5 px-4 text-right">
                                  <div className="inline-flex items-center justify-end gap-2">
                                    <button
                                      type="button"
                                      onClick={() => handleOpenAskQuestion(s)}
                                      className="inline-flex items-center gap-1.5 px-3 py-1.5 bg-sky-50 hover:bg-sky-600 text-sky-700 hover:text-white border border-sky-200 hover:border-sky-600 rounded-lg font-bold text-[11px] transition-all shadow-sm"
                                    >
                                      <MessageSquarePlus className="w-3.5 h-3.5" />
                                      <span>Ask Viva Question</span>
                                    </button>
                                    <button
                                      onClick={() => handleInspectStudentReport(s)}
                                      className="px-3.5 py-1.5 bg-indigo-50 hover:bg-indigo-600 text-indigo-700 hover:text-white border border-indigo-200 hover:border-indigo-600 rounded-lg font-bold text-[11px] transition-all shadow-sm"
                                    >
                                      Inspect Report
                                    </button>
                                  </div>
                                </td>
                              </tr>
                            ))}
                          </tbody>
                        </table>
                      </div>
                    )}
                  </div>
                );
              })
            )}
          </div>
        </div>
      )}

      {/* TAB 2: AUTHOR CODING QUESTIONS */}
      {activeTab === 'authoring' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
          {/* Left Form: Create New Coding Problem */}
          <div className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-5">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <PlusCircle className="w-5 h-5 text-indigo-600" />
                <h3 className="font-bold text-slate-900 text-base">Author New Coding Question</h3>
              </div>
              <button
                type="button"
                onClick={() => setShowCreateClassModal(true)}
                className="text-[11px] text-indigo-600 hover:text-indigo-800 font-bold flex items-center gap-1"
              >
                <FolderPlus className="w-3.5 h-3.5" />
                <span>+ Create Group</span>
              </button>
            </div>

            {assignmentSuccess && (
              <div className="p-3 bg-emerald-50 border border-emerald-200 text-emerald-800 rounded-xl text-xs flex items-center gap-2 animate-fadeIn font-semibold">
                <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                <span>Coding question successfully published to designated student group!</span>
              </div>
            )}

            <form onSubmit={handleCreateAssignment} className="space-y-4 text-xs">
              {/* Target Classroom Selection */}
              <div>
                <label className="block font-mono font-bold uppercase tracking-wider text-slate-700 mb-1">
                  Assign to Student Group:
                </label>
                <select
                  value={targetClassroomId}
                  onChange={(e) => setTargetClassroomId(e.target.value)}
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500"
                >
                  {classrooms.map((c) => (
                    <option key={c.id} value={c.id}>
                      {c.name} ({c.code}) — {c.teacher_name}
                    </option>
                  ))}
                  <option value="">All Groups (Open Global Access)</option>
                </select>
                <p className="text-[10px] text-slate-500 mt-1">
                  Only students enrolled in this group will see this problem in their task selector.
                </p>
              </div>

              <div>
                <label className="block font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                  Problem Title
                </label>
                <input
                  type="text"
                  required
                  value={newTitle}
                  onChange={(e) => setNewTitle(e.target.value)}
                  onInvalid={(e) => (e.target as HTMLInputElement).setCustomValidity('Enter Problem Title')}
                  onInput={(e) => (e.target as HTMLInputElement).setCustomValidity('')}
                  placeholder="Enter Problem Title"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3.5 py-2.5 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-medium"
                />
              </div>

              <div>
                <label className="block font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                  Problem Description & Requirements
                </label>
                <textarea
                  required
                  rows={4}
                  value={newDescription}
                  onChange={(e) => setNewDescription(e.target.value)}
                  onInvalid={(e) => (e.target as HTMLTextAreaElement).setCustomValidity('Enter Problem Description')}
                  onInput={(e) => (e.target as HTMLTextAreaElement).setCustomValidity('')}
                  placeholder="Enter Problem Description"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl p-3 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-sans leading-relaxed"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="block font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                    Difficulty Level
                  </label>
                  <select
                    value={newDifficulty}
                    onChange={(e) => setNewDifficulty(e.target.value as any)}
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-slate-800 font-medium focus:outline-none focus:ring-2 focus:ring-indigo-500"
                  >
                    <option value="easy">Easy (Foundational)</option>
                    <option value="medium">Medium (Control Flow / Recursion)</option>
                    <option value="hard">Hard (Complex Invariants)</option>
                  </select>
                </div>

                <div>
                  <label className="block font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                    Concept Tags
                  </label>
                  <input
                    type="text"
                    value={newTags}
                    onChange={(e) => setNewTags(e.target.value)}
                    placeholder="Enter Concept Tags"
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono"
                  />
                </div>
              </div>

              {/* Sample Test Case: Input and Output */}
              <div className="bg-slate-50 border border-slate-200 rounded-xl p-3.5 space-y-3">
                <div className="flex items-center justify-between">
                  <label className="block font-mono font-bold uppercase tracking-wider text-slate-800 text-[11px]">
                    Sample Test Case (Input &amp; Expected Output)
                  </label>
                </div>
                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block font-mono font-semibold uppercase tracking-wider text-slate-600 text-[10px] mb-1">
                      Sample Input
                    </label>
                    <textarea
                      rows={2}
                      value={newSampleInput}
                      onChange={(e) => setNewSampleInput(e.target.value)}
                      placeholder="Enter Sample Input"
                      className="w-full bg-white border border-slate-300 rounded-xl p-2.5 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono text-[11px]"
                    />
                  </div>
                  <div>
                    <label className="block font-mono font-semibold uppercase tracking-wider text-slate-600 text-[10px] mb-1">
                      Expected Output
                    </label>
                    <textarea
                      rows={2}
                      value={newSampleOutput}
                      onChange={(e) => setNewSampleOutput(e.target.value)}
                      placeholder="Enter Expected Output"
                      className="w-full bg-white border border-slate-300 rounded-xl p-2.5 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-mono text-[11px]"
                    />
                  </div>
                </div>
                <p className="text-[10px] text-slate-500">
                  Providing a sample input and expected output helps students verify their solution and tests program correctness.
                </p>
              </div>

              <button
                type="submit"
                disabled={isCreatingAssignment}
                className="w-full py-3 px-4 rounded-xl font-bold bg-indigo-600 hover:bg-indigo-700 text-white shadow-md shadow-indigo-500/20 transition-all flex items-center justify-center gap-2"
              >
                <PlusCircle className="w-4 h-4" />
                <span>{isCreatingAssignment ? 'Publishing...' : 'Publish to Target Group'}</span>
              </button>
            </form>
          </div>

          {/* Right Side: Published Assignments List */}
          <div className="space-y-4">
            <h3 className="font-bold text-slate-900 text-base flex items-center gap-2">
              <BookOpen className="w-4 h-4 text-indigo-600" />
              <span>My Published Coding Questions ({assignments.length})</span>
            </h3>

            {assignments.length === 0 ? (
              <div className="bg-white border border-slate-200 rounded-2xl p-8 text-center space-y-2">
                <BookOpen className="w-8 h-8 text-slate-300 mx-auto" />
                <p className="text-xs font-semibold text-slate-700">No coding questions published by you yet</p>
                <p className="text-[11px] text-slate-400 max-w-sm mx-auto">
                  Use the authoring form on the left to create and publish programming questions with sample test inputs and outputs for your student groups.
                </p>
              </div>
            ) : (
              <div className="space-y-3">
                {assignments.map((a) => (
                  <div key={a.id} className="bg-white border border-slate-200 rounded-2xl p-5 shadow-sm space-y-3">
                    <div className="flex items-center justify-between">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className={`text-[10px] font-mono uppercase px-2 py-0.5 rounded font-bold ${
                          a.difficulty === 'easy'
                            ? 'bg-emerald-50 text-emerald-800 border border-emerald-200'
                            : a.difficulty === 'medium'
                            ? 'bg-amber-50 text-amber-800 border border-amber-200'
                            : 'bg-rose-50 text-rose-800 border border-rose-200'
                        }`}>
                          {a.difficulty}
                        </span>
                        <h4 className="font-bold text-slate-900 text-sm">{a.title}</h4>
                        {a.classroom_name && (
                          <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-sky-50 text-sky-800 border border-sky-200 font-bold">
                            Assigned to: {a.classroom_name}
                          </span>
                        )}
                      </div>

                      <button
                        onClick={() => handleDeleteAssignment(a.id)}
                        className="p-1 text-slate-400 hover:text-rose-600 transition-colors"
                        title="Delete assignment"
                      >
                        <Trash2 className="w-3.5 h-3.5" />
                      </button>
                    </div>

                    <p className="text-xs text-slate-600 leading-relaxed">{a.description}</p>

                    {/* Sample Test Case Preview */}
                    {(a.sample_input || a.sample_output) && (
                      <div className="bg-slate-50 border border-slate-200 rounded-xl p-3 text-[11px] font-mono grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                        {a.sample_input && (
                          <div>
                            <span className="text-[10px] uppercase font-bold text-slate-500 block mb-1">Sample Input:</span>
                            <div className="text-slate-800 bg-white px-2.5 py-1.5 rounded-lg border border-slate-200 font-mono text-[11px] whitespace-pre-wrap">
                              {a.sample_input}
                            </div>
                          </div>
                        )}
                        {a.sample_output && (
                          <div>
                            <span className="text-[10px] uppercase font-bold text-emerald-700 block mb-1">Expected Output:</span>
                            <div className="text-emerald-800 bg-white px-2.5 py-1.5 rounded-lg border border-emerald-200 font-mono text-[11px] whitespace-pre-wrap font-semibold">
                              {a.sample_output}
                            </div>
                          </div>
                        )}
                      </div>
                    )}

                    {/* Concept Tags */}
                    {a.concept_tags && a.concept_tags.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 pt-1">
                        {a.concept_tags.map((tag, i) => (
                          <span key={i} className="text-[10px] font-mono px-2 py-0.5 rounded bg-slate-100 border border-slate-200 text-indigo-700 font-semibold">
                            #{tag}
                          </span>
                        ))}
                      </div>
                    )}

                    <div className="text-[10px] text-slate-500 font-mono flex items-center justify-between pt-1">
                      <span>Created by: {a.created_by}</span>
                      <span>{new Date(a.created_at).toLocaleDateString()}</span>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>
      )}

      {/* MODAL: CREATE NEW CLASSROOM GROUP */}
      {showCreateClassModal && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fadeIn">
          <div className="bg-white border border-slate-200 rounded-3xl max-w-md w-full p-6 shadow-2xl space-y-4">
            <div className="flex items-center justify-between border-b border-slate-100 pb-3">
              <div className="flex items-center gap-2">
                <FolderPlus className="w-5 h-5 text-indigo-600" />
                <h3 className="font-bold text-slate-900 text-base">Create Student Group</h3>
              </div>
              <button
                onClick={() => setShowCreateClassModal(false)}
                className="text-slate-400 hover:text-slate-700 font-bold"
              >
                &times;
              </button>
            </div>

            {classCreateError && (
              <p className="text-xs text-rose-600 bg-rose-50 border border-rose-200 p-2 rounded-xl">
                {classCreateError}
              </p>
            )}

            <form onSubmit={handleCreateNewClassroom} className="space-y-3 text-xs">
              <div>
                <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                  Group / Class Name
                </label>
                <input
                  type="text"
                  required
                  value={newClassName}
                  onChange={(e) => setNewClassName(e.target.value)}
                  onInvalid={(e) => (e.target as HTMLInputElement).setCustomValidity('Enter Group Name')}
                  onInput={(e) => (e.target as HTMLInputElement).setCustomValidity('')}
                  placeholder="Enter Group Name"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-medium"
                />
              </div>

              <div>
                <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                  Class Enrollment Code (Given to Students)
                </label>
                <input
                  type="text"
                  required
                  value={newClassCode}
                  onChange={(e) => setNewClassCode(e.target.value.toUpperCase())}
                  onInvalid={(e) => (e.target as HTMLInputElement).setCustomValidity('Enter Group Code')}
                  onInput={(e) => (e.target as HTMLInputElement).setCustomValidity('')}
                  placeholder="Enter Group Code"
                  className="w-full uppercase font-mono bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500 font-bold"
                />
              </div>

              <div>
                <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                  Group Description
                </label>
                <textarea
                  rows={2}
                  value={newClassDesc}
                  onChange={(e) => setNewClassDesc(e.target.value)}
                  placeholder="Enter Group Description"
                  className="w-full bg-slate-50 border border-slate-300 rounded-xl p-2.5 text-slate-900 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                />
              </div>

              <div className="pt-2 flex items-center justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowCreateClassModal(false)}
                  className="px-4 py-2 text-slate-600 font-bold hover:bg-slate-100 rounded-xl"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={isCreatingClass}
                  className="px-4 py-2 bg-indigo-600 hover:bg-indigo-700 text-white font-bold rounded-xl shadow-sm"
                >
                  {isCreatingClass ? 'Creating...' : 'Create Group'}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}

      {/* DETAILED STUDENT REPORT MODAL */}
      {inspectingSession && (
        <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-black/50 backdrop-blur-sm animate-fadeIn overflow-y-auto">
          <div className="bg-white border border-slate-200 rounded-3xl max-w-4xl w-full p-6 sm:p-8 shadow-2xl space-y-6 my-8 max-h-[90vh] overflow-y-auto text-slate-800">
            {/* Modal Header */}
            <div className="flex items-center justify-between border-b border-slate-200 pb-4 print:hidden">
              <div>
                <div className="flex items-center gap-2">
                  <span className="text-xs font-mono font-bold px-2 py-0.5 rounded bg-sky-50 text-sky-700 border border-sky-200">
                    Comprehensive Student Report
                  </span>
                  <span className="text-xs text-slate-500 font-mono">Group: {inspectingSession.classroom_name || 'Group Alpha'}</span>
                </div>
                <h3 className="text-xl font-bold text-slate-900 mt-1">
                  {inspectingSession.student_name} <span className="text-slate-500 text-sm font-normal">({inspectingSession.student_id})</span>
                </h3>
                <p className="text-xs text-slate-500">Problem Task: {inspectingSession.title}</p>
              </div>

              <button
                onClick={() => setInspectingSession(null)}
                className="text-slate-400 hover:text-slate-700 text-2xl font-bold px-2"
              >
                &times;
              </button>
            </div>

            {isLoadingReport ? (
              <div className="py-12 text-center text-xs text-slate-500 font-mono animate-pulse">
                Loading student report, AST metrics, and viva evaluations...
              </div>
            ) : (
              <div className="space-y-6">
                {studentReport ? (
                  <ComprehensionReportTemplate
                    report={studentReport}
                    session={inspectingSession}
                    features={studentFeatures}
                    currentUser={currentUser}
                  />
                ) : (
                  <div className="py-8 text-center text-xs text-slate-500 font-mono">
                    No report synthesized yet for this student session.
                  </div>
                )}

                {/* Instructor Ground-Truth Annotation Form */}
                <div className="p-5 rounded-2xl bg-indigo-50/50 border border-indigo-200 space-y-4 print:hidden">
                  <div className="flex items-center gap-2">
                    <ShieldCheck className="w-5 h-5 text-indigo-700" />
                    <h4 className="font-bold text-indigo-950 text-sm">
                      Instructor Ground-Truth Review & Verification
                    </h4>
                  </div>

                  {reviewSuccess && (
                    <div className="p-3 bg-emerald-100 border border-emerald-300 text-emerald-900 rounded-xl text-xs flex items-center gap-2 font-semibold">
                      <CheckCircle2 className="w-4 h-4 text-emerald-700" />
                      <span>Review submitted! This record will serve as ground-truth for scientific evaluation.</span>
                    </div>
                  )}

                  <form onSubmit={handleSubmitInstructorReview} className="space-y-3 text-xs">
                    <div className="grid grid-cols-2 gap-4">
                      <div>
                        <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                          Final Instructor Verdict
                        </label>
                        <select
                          value={assignedLabel}
                          onChange={(e) => setAssignedLabel(e.target.value)}
                          className="w-full bg-white border border-slate-300 rounded-xl px-3 py-2 text-slate-900 font-semibold focus:outline-none focus:ring-2 focus:ring-indigo-500"
                        >
                          <option value="Understood">Understood (Solid conceptual mastery)</option>
                          <option value="Partial Understanding">Partial Understanding (Gaps present)</option>
                          <option value="Possible Misconception">Possible Misconception (Definite flaw detected)</option>
                        </select>
                      </div>

                      <div>
                        <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                          Agreement with AI Assessment
                        </label>
                        <div className="flex items-center gap-3 mt-2">
                          <label className="inline-flex items-center gap-1.5 cursor-pointer">
                            <input
                              type="radio"
                              name="agree"
                              checked={agreeWithAi === true}
                              onChange={() => setAgreeWithAi(true)}
                              className="text-indigo-600"
                            />
                            <span>Agree with AI</span>
                          </label>
                          <label className="inline-flex items-center gap-1.5 cursor-pointer">
                            <input
                              type="radio"
                              name="agree"
                              checked={agreeWithAi === false}
                              onChange={() => setAgreeWithAi(false)}
                              className="text-indigo-600"
                            />
                            <span>Override AI</span>
                          </label>
                        </div>
                      </div>
                    </div>

                    <div>
                      <label className="block font-mono font-semibold uppercase text-slate-700 mb-1">
                        Supervisor Qualitative Notes
                      </label>
                      <textarea
                        rows={2}
                        value={feedbackNotes}
                        onChange={(e) => setFeedbackNotes(e.target.value)}
                        placeholder="Enter Qualitative Notes"
                        className="w-full bg-white border border-slate-300 rounded-xl p-2.5 text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-indigo-500"
                      />
                    </div>

                    <div className="flex items-center justify-end gap-3 pt-1">
                      <button
                        type="button"
                        onClick={() => setInspectingSession(null)}
                        className="px-4 py-2 text-slate-600 hover:text-slate-900 font-semibold"
                      >
                        Close
                      </button>
                      <button
                        type="submit"
                        disabled={isSubmittingReview}
                        className="px-5 py-2.5 rounded-xl font-bold bg-indigo-600 hover:bg-indigo-700 text-white shadow-md transition-all disabled:opacity-50"
                      >
                        {isSubmittingReview ? 'Submitting...' : 'Save Ground-Truth Review'}
                      </button>
                    </div>
                  </form>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Ask Viva Question Modal */}
      {askQuestionSession && (
        <div className="fixed inset-0 bg-slate-900/50 backdrop-blur-sm z-50 flex items-center justify-center p-4">
          <div className="bg-white border border-slate-200 rounded-2xl max-w-2xl w-full max-h-[90vh] flex flex-col shadow-2xl overflow-hidden">
            <div className="px-6 py-4 border-b border-slate-200 flex items-center justify-between bg-slate-50">
              <div>
                <span className="text-[10px] font-mono uppercase tracking-wider font-bold text-sky-700">
                  Targeted Follow-Up Viva
                </span>
                <h3 className="text-base font-bold text-slate-900">
                  {askQuestionSession.student_name} ({askQuestionSession.student_id}) &bull; {askQuestionSession.title}
                </h3>
              </div>
              <button
                type="button"
                onClick={() => setAskQuestionSession(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-slate-700 hover:bg-slate-200/70 transition-colors"
              >
                <X className="w-5 h-5" />
              </button>
            </div>

            <div className="p-6 overflow-y-auto space-y-6">
              <form onSubmit={handleSendTeacherQuestion} className="space-y-4">
                <div>
                  <label className="block text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                    Targeted Follow-Up Question
                  </label>
                  <textarea
                    rows={3}
                    required
                    minLength={5}
                    value={teacherQuestionText}
                    onChange={(e) => setTeacherQuestionText(e.target.value)}
                    placeholder="e.g., What does your function return if n <= 0, and how does the accumulator state change?"
                    className="w-full bg-slate-50 border border-slate-300 rounded-xl p-3 text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:bg-white"
                  />
                </div>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                  <div>
                    <label className="block text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                      Concept Focus
                    </label>
                    <input
                      type="text"
                      value={teacherQuestionConcept}
                      onChange={(e) => setTeacherQuestionConcept(e.target.value)}
                      placeholder="e.g., Boundary Invariant"
                      className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:bg-white"
                    />
                  </div>
                  <div>
                    <label className="block text-[11px] font-mono font-semibold uppercase tracking-wider text-slate-700 mb-1">
                      Expected Reasoning (Optional)
                    </label>
                    <input
                      type="text"
                      value={teacherExpectedReasoning}
                      onChange={(e) => setTeacherExpectedReasoning(e.target.value)}
                      placeholder="Key mechanism expected in answer"
                      className="w-full bg-slate-50 border border-slate-300 rounded-xl px-3 py-2 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:bg-white"
                    />
                  </div>
                </div>

                {teacherQError && (
                  <div className="p-2.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
                    {teacherQError}
                  </div>
                )}
                {teacherQSuccess && (
                <div className="flex items-center gap-2">
                  <div className="p-2.5 rounded-xl bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 font-medium flex items-center gap-2">
                    <CheckCircle2 className="w-4 h-4 text-emerald-600" />
                    <span>Question sent! It is now visible in the student's Follow-ups page.</span>
                  </div>
                </div>
                )}

                <div className="flex items-center justify-end gap-3">
                  <button
                    type="button"
                    onClick={() => setAskQuestionSession(null)}
                    className="px-4 py-2 text-xs font-semibold text-slate-600 hover:text-slate-900"
                  >
                    Close
                  </button>
                  <button
                    type="submit"
                    disabled={!teacherQuestionText.trim() || isSendingTeacherQ}
                    className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-bold text-xs shadow-sm disabled:opacity-50 transition-all"
                  >
                    <Send className="w-3.5 h-3.5" />
                    <span>{isSendingTeacherQ ? 'Sending...' : 'Send Viva Question'}</span>
                  </button>
                </div>
              </form>

              {/* Existing Viva Questions & Student Responses for This Session */}
              <div className="border-t border-slate-200 pt-4 space-y-3">
                <h4 className="text-xs font-mono font-bold uppercase tracking-wider text-slate-700">
                  Session Viva Questions & Student Responses ({sessionVivaQuestions.length})
                </h4>
                {isLoadingVivaQs ? (
                  <p className="text-xs text-slate-500">Loading session viva questions...</p>
                ) : sessionVivaQuestions.length === 0 ? (
                  <p className="text-xs text-slate-500 italic">No viva questions recorded for this session yet.</p>
                ) : (
                  <div className="space-y-3">
                    {sessionVivaQuestions.map((vq, i) => {
                      const isTeacher = (vq.rubric as any)?.source === 'teacher';
                      return (
                        <div key={vq.id} className="p-3.5 rounded-xl border border-slate-200 bg-slate-50/70 space-y-2 text-xs">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-bold text-slate-900">
                              Q{i + 1}: {vq.concept}
                            </span>
                            <div className="flex items-center gap-1.5">
                              {isTeacher && (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-indigo-50 text-indigo-700 border border-indigo-200">
                                  Instructor Question
                                </span>
                              )}
                              {vq.assessment ? (
                                <span className={`px-2 py-0.5 rounded-full text-[10px] font-bold border ${
                                  vq.assessment.answer_label === 'Correct'
                                    ? 'bg-emerald-50 text-emerald-800 border-emerald-300'
                                    : vq.assessment.answer_label === 'Partially Correct'
                                    ? 'bg-amber-50 text-amber-800 border-amber-300'
                                    : 'bg-rose-50 text-rose-800 border-rose-300'
                                }`}>
                                  {vq.assessment.answer_label}
                                </span>
                              ) : (
                                <span className="px-2 py-0.5 rounded-full text-[10px] font-bold bg-slate-100 text-slate-600 border border-slate-200">
                                  Awaiting Student Answer
                                </span>
                              )}
                            </div>
                          </div>
                          <p className="text-slate-800 font-medium">{vq.question_text}</p>
                          {vq.assessment && (
                            <div className="bg-white p-2.5 rounded-lg border border-slate-200 space-y-1">
                              <div className="text-[10px] font-mono uppercase text-slate-500 font-bold">
                                Student Response:
                              </div>
                              <p className="text-slate-700 italic">"{vq.assessment.student_answer}"</p>
                            </div>
                          )}
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
