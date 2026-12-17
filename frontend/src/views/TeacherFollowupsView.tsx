import React, { useState, useEffect } from 'react';
import {
  MessageSquare,
  Send,
  CheckCircle2,
  Clock,
  RefreshCw,
  BookOpen,
  Info,
} from 'lucide-react';
import { AuthUser, VivaQuestion } from '../types';
import { api } from '../services/api';

type TeacherFollowupItem = VivaQuestion & {
  session_title?: string;
  student_id?: string;
  student_name?: string;
  teacher_name?: string;
};

interface TeacherFollowupsViewProps {
  currentUser: AuthUser | null;
}

export const TeacherFollowupsView: React.FC<TeacherFollowupsViewProps> = ({ currentUser }) => {
  const [items, setItems] = useState<TeacherFollowupItem[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [submittingId, setSubmittingId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const fetchFollowups = async () => {
    if (!currentUser?.id) return;
    setIsLoading(true);
    setError(null);
    try {
      const data = await api.getTeacherQuestionsByStudent(currentUser.id);
      setItems(data);
    } catch (err: any) {
      setError(err.message || 'Failed to load instructor follow-up questions.');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchFollowups();
  }, [currentUser?.id]);

  const handleAnswerSubmit = async (questionId: string) => {
    const answerText = (drafts[questionId] || '').trim();
    if (!answerText || submittingId) return;
    setSubmittingId(questionId);
    setError(null);
    try {
      const assessment = await api.submitVivaAnswer(questionId, answerText);
      setItems((prev) =>
        prev.map((item) =>
          item.id === questionId
            ? { ...item, has_answer: true, assessment }
            : item
        )
      );
      setDrafts((prev) => {
        const next = { ...prev };
        delete next[questionId];
        return next;
      });
    } catch (err: any) {
      setError(err.message || 'Failed to submit follow-up answer.');
    } finally {
      setSubmittingId(null);
    }
  };

  const pendingCount = items.filter((i) => !i.has_answer && !i.assessment).length;

  return (
    <div className="max-w-5xl mx-auto px-4 sm:px-6 py-8 space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4 bg-white border border-slate-200 p-5 rounded-2xl shadow-sm">
        <div>
          <div className="flex items-center gap-2">
            <span className="text-[11px] font-mono px-2.5 py-0.5 rounded bg-indigo-50 text-indigo-700 border border-indigo-200 font-bold uppercase">
              Instructor Follow-ups
            </span>
            {pendingCount > 0 && (
              <span className="text-[11px] font-mono px-2 py-0.5 rounded-full bg-amber-50 text-amber-800 border border-amber-300 font-bold">
                {pendingCount} Pending
              </span>
            )}
          </div>
          <h2 className="text-xl font-bold text-slate-900 mt-1">Teacher Follow-Up Viva Questions</h2>
          <p className="text-xs text-slate-500 mt-0.5">
            Targeted questions sent by your instructor after reviewing your completed sessions.
          </p>
        </div>

        <button
          onClick={fetchFollowups}
          disabled={isLoading}
          className="px-3.5 py-2 rounded-xl bg-slate-100 hover:bg-slate-200 text-slate-700 border border-slate-200 text-xs font-semibold flex items-center gap-1.5 transition-colors"
        >
          <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
          <span>Refresh</span>
        </button>
      </div>

      <div className="p-3.5 rounded-xl bg-sky-50/70 border border-sky-200 text-xs text-sky-900 flex items-start gap-2.5">
        <Info className="w-4 h-4 text-sky-600 shrink-0 mt-0.5" />
        <span>
          Your responses here are sent directly to your instructor for review and <strong>do not alter</strong> your existing AI diagnosis verdict or diagnostic score.
        </span>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-rose-50 border border-rose-200 text-xs text-rose-700 font-medium">
          {error}
        </div>
      )}

      {isLoading ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-10 text-center text-xs text-slate-500">
          Loading instructor follow-up questions...
        </div>
      ) : items.length === 0 ? (
        <div className="bg-white border border-slate-200 rounded-2xl p-12 text-center space-y-2 shadow-sm">
          <div className="w-12 h-12 mx-auto rounded-2xl bg-slate-100 border border-slate-200 flex items-center justify-center text-slate-400">
            <MessageSquare className="w-6 h-6" />
          </div>
          <h3 className="text-base font-bold text-slate-800">No Follow-Up Questions Yet</h3>
          <p className="text-xs text-slate-500 max-w-md mx-auto">
            When your instructor asks a follow-up question on any of your sessions, it will appear here for you to answer.
          </p>
        </div>
      ) : (
        <div className="space-y-4">
          {items.map((item) => {
            const isAnswered = item.has_answer || !!item.assessment;
            const draft = drafts[item.id] || '';
            const isSubmitting = submittingId === item.id;

            return (
              <div key={item.id} className="bg-white border border-slate-200 rounded-2xl p-6 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-3">
                  <div className="flex items-center gap-2">
                    <BookOpen className="w-4 h-4 text-indigo-600" />
                    <span className="text-sm font-bold text-slate-900">
                      {item.session_title || 'Coding Session'}
                    </span>
                    <span className="text-xs text-slate-400">&bull;</span>
                    <span className="text-xs font-medium text-indigo-700">
                      Asked by {item.teacher_name || 'Instructor'}
                    </span>
                  </div>

                  <div className="flex items-center gap-2">
                    <span className="text-[11px] font-mono px-2 py-0.5 rounded bg-slate-100 text-slate-700 border border-slate-200">
                      {item.concept}
                    </span>
                    {isAnswered ? (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-emerald-50 text-emerald-800 border border-emerald-300">
                        <CheckCircle2 className="w-3 h-3" />
                        <span>Answered</span>
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-amber-50 text-amber-800 border border-amber-300">
                        <Clock className="w-3 h-3" />
                        <span>Pending Response</span>
                      </span>
                    )}
                  </div>
                </div>

                <div className="bg-slate-50 border border-slate-200 rounded-xl p-4">
                  <p className="text-sm font-medium text-slate-900 leading-relaxed">{item.question_text}</p>
                </div>

                {isAnswered && item.assessment ? (
                  <div className="bg-emerald-50/40 border border-emerald-200 rounded-xl p-4 space-y-1.5">
                    <div className="text-[11px] font-mono uppercase text-emerald-800 font-bold">
                      Your Submitted Response:
                    </div>
                    <p className="text-xs text-slate-800 italic leading-relaxed">
                      "{item.assessment.student_answer}"
                    </p>
                  </div>
                ) : (
                  <div className="space-y-3">
                    <textarea
                      rows={3}
                      value={draft}
                      onChange={(e) => setDrafts((prev) => ({ ...prev, [item.id]: e.target.value }))}
                      placeholder="Write your explanation for your instructor..."
                      disabled={isSubmitting}
                      className="w-full bg-slate-50 border border-slate-300 rounded-xl p-3 text-xs text-slate-900 placeholder-slate-400 focus:outline-none focus:ring-2 focus:ring-sky-500 focus:bg-white"
                    />
                    <div className="flex justify-end">
                      <button
                        type="button"
                        onClick={() => handleAnswerSubmit(item.id)}
                        disabled={!draft.trim() || isSubmitting}
                        className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-sky-600 hover:bg-sky-700 text-white font-bold text-xs shadow-sm disabled:opacity-50 transition-all"
                      >
                        <Send className="w-3.5 h-3.5" />
                        <span>{isSubmitting ? 'Sending Response...' : 'Send Follow-Up Answer'}</span>
                      </button>
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
};
