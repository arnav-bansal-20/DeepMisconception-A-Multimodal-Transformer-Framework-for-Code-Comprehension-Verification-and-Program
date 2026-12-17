
import React, { useState, useEffect } from 'react';
import { Navbar, ActiveTab } from './components/Navbar';
import { LoginView } from './views/LoginView';
import { WorkspaceView } from './views/WorkspaceView';
import { VivaView } from './views/VivaView';
import { AssessmentResultsView } from './views/AssessmentResultsView';
import { SessionHistoryView } from './views/SessionHistoryView';
import { InstructorDashboardView } from './views/InstructorDashboardView';
import { TeacherFollowupsView } from './views/TeacherFollowupsView';
import { CodingSession, CodeSubmission, AuthUser } from './types';
import { api, getAuthToken, setAuthToken, clearAuthToken } from './services/api';

interface ErrorBoundaryProps {
  children: React.ReactNode;
  onReset?: () => void;
}

interface ErrorBoundaryState {
  hasError: boolean;
  error: Error | null;
}

class ErrorBoundary extends React.Component<ErrorBoundaryProps, ErrorBoundaryState> {
  constructor(props: ErrorBoundaryProps) {
    super(props);
    this.state = { hasError: false, error: null };
  }

  static getDerivedStateFromError(error: Error): ErrorBoundaryState {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: any) {
    console.error('Unhandled UI Error caught by boundary:', error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="max-w-xl mx-auto my-12 p-6 bg-white border border-rose-200 rounded-2xl shadow-sm text-center space-y-4">
          <div className="w-12 h-12 mx-auto rounded-full bg-rose-50 border border-rose-200 flex items-center justify-center text-rose-600 font-bold text-xl">
            ⚠️
          </div>
          <h3 className="text-lg font-bold text-slate-900">Something went wrong</h3>
          <p className="text-xs text-slate-600 font-mono bg-slate-50 p-3 rounded-xl border border-slate-200 break-words text-left">
            {this.state.error?.message || 'Unknown render error'}
          </p>
          <button
            onClick={() => {
              this.setState({ hasError: false, error: null });
              if (this.props.onReset) this.props.onReset();
            }}
            className="px-4 py-2 bg-sky-600 hover:bg-sky-500 text-white font-bold text-xs rounded-xl shadow-sm transition-colors"
          >
            Reload View
          </button>
        </div>
      );
    }
    return this.props.children;
  }
}

export const App: React.FC = () => {
  const [currentUser, setCurrentUser] = useState<AuthUser | null>(null);
  const [activeTab, setActiveTab] = useState<ActiveTab>(() => {
    const savedTab = localStorage.getItem('deepmisconception_active_tab') as ActiveTab | null;
    return savedTab || 'history';
  });
  const [currentSession, setCurrentSession] = useState<CodingSession | null>(null);
  const [serverOnline, setServerOnline] = useState<boolean>(true);

  const updateActiveTab = (tab: ActiveTab) => {
    setActiveTab(tab);
    localStorage.setItem('deepmisconception_active_tab', tab);
  };

  // Restore & verify JWT authenticated user from localStorage on mount
  useEffect(() => {
    const token = getAuthToken();
    const savedUser = localStorage.getItem('deepmisconception_auth_user');
    if (token && savedUser) {
      try {
        const user = JSON.parse(savedUser) as AuthUser;
        setCurrentUser(user);
        const savedTab = localStorage.getItem('deepmisconception_active_tab') as ActiveTab | null;
        if (user.role === 'teacher') {
          updateActiveTab('instructor');
        } else if (savedTab && savedTab !== 'instructor') {
          updateActiveTab(savedTab);
        } else {
          updateActiveTab('history');
        }
        api.getMe().then((verifiedUser) => {
          setCurrentUser(verifiedUser);
          localStorage.setItem('deepmisconception_auth_user', JSON.stringify(verifiedUser));
        }).catch(() => {
          // Token expired or invalid
          clearAuthToken();
          localStorage.removeItem('deepmisconception_auth_user');
          localStorage.removeItem('deepmisconception_active_tab');
          setCurrentUser(null);
        });
      } catch {
        clearAuthToken();
        localStorage.removeItem('deepmisconception_auth_user');
        localStorage.removeItem('deepmisconception_active_tab');
      }
    } else if (savedUser && !token) {
      localStorage.removeItem('deepmisconception_auth_user');
      localStorage.removeItem('deepmisconception_active_tab');
    }
  }, []);

  // Poll backend health
  useEffect(() => {
    const checkServer = async () => {
      try {
        const health = await api.getHealth();
        if (health.status === 'healthy') {
          setServerOnline(true);
        }
      } catch (err) {
        setServerOnline(false);
      }
    };
    checkServer();
    const interval = setInterval(checkServer, 15000);
    return () => clearInterval(interval);
  }, []);

  // Restore current session from localStorage
  useEffect(() => {
    const saved = localStorage.getItem('deepmisconception_active_session');
    if (saved) {
      try {
        const parsed = JSON.parse(saved);
        setCurrentSession(parsed);
      } catch {
        // ignore corrupted session record
      }
    }
  }, []);

  const handleStartProblem = async (assignment: import('./types').Assignment) => {
    if (!currentUser) return;
    try {
      const session = await api.createSession({
        student_id: currentUser.id,
        student_name: currentUser.name,
        classroom_id: currentUser.classroomId,
        classroom_name: currentUser.classroomName,
        teacher_id: currentUser.teacherId,
        teacher_name: currentUser.teacherName,
        title: assignment.title,
      });
      setCurrentSession(session);
      localStorage.setItem('deepmisconception_active_session', JSON.stringify(session));
      updateActiveTab('workspace');
    } catch (err: any) {
      alert(`Could not start problem: ${err.message}`);
    }
  };

  const handleLogin = async (user: AuthUser, token?: string) => {
    if (token) {
      setAuthToken(token);
    }
    setCurrentUser(user);
    localStorage.setItem('deepmisconception_auth_user', JSON.stringify(user));
    if (user.role === 'teacher') {
      updateActiveTab('instructor');
    } else {
      updateActiveTab('history');
    }
  };

  const handleLogout = () => {
    clearAuthToken();
    setCurrentUser(null);
    localStorage.removeItem('deepmisconception_auth_user');
    localStorage.removeItem('deepmisconception_active_tab');
    localStorage.removeItem('deepmisconception_instructor_tab');
    updateActiveTab('history');
  };

  const handleSelectSession = (session: CodingSession) => {
    setCurrentSession(session);
    localStorage.setItem('deepmisconception_active_session', JSON.stringify(session));
    if (session.status === 'completed' || session.status === 'reviewed' || session.has_report) {
      updateActiveTab('assessment');
    } else {
      updateActiveTab('workspace');
    }
  };

  const handleCodeSubmitted = (submission: CodeSubmission) => {
    // Code submitted
  };

  // Safe tab change enforcing role boundary
  const handleTabChange = (targetTab: ActiveTab) => {
    if (targetTab === 'instructor' && currentUser?.role !== 'teacher') {
      // Students cannot enter instructor studio
      updateActiveTab('history');
      return;
    }
    updateActiveTab(targetTab);
  };

  // If not logged in, show the Login Page
  if (!currentUser) {
    return <LoginView onLogin={handleLogin} />;
  }

  return (
    <div className="min-h-screen bg-slate-50 text-slate-800 flex flex-col font-sans selection:bg-sky-500/20 selection:text-sky-900">
      <Navbar
        activeTab={activeTab}
        setActiveTab={handleTabChange}
        currentSession={currentSession}
        serverStatus={serverOnline}
        currentUser={currentUser}
        onLogout={handleLogout}
      />

      <main className="flex-1 pb-12">
        <ErrorBoundary onReset={() => updateActiveTab('workspace')}>
          {activeTab === 'workspace' && (
            <WorkspaceView
              session={currentSession}
              currentUser={currentUser}
              onCodeSubmitted={handleCodeSubmitted}
              onNavigateToViva={() => updateActiveTab('viva')}
              onNavigateToResults={() => updateActiveTab('assessment')}
              onStartProblem={handleStartProblem}
              onSelectSession={handleSelectSession}
            />
          )}

          {activeTab === 'viva' && (
            <VivaView
              session={currentSession}
              onNavigateToResults={() => updateActiveTab('assessment')}
            />
          )}

          {activeTab === 'assessment' && (
            <AssessmentResultsView
              session={currentSession}
              currentUser={currentUser}
              onNavigateToWorkspace={() => updateActiveTab('workspace')}
              onSelectSession={handleSelectSession}
            />
          )}

          {activeTab === 'followups' && currentUser.role === 'student' && (
            <TeacherFollowupsView currentUser={currentUser} />
          )}

          {activeTab === 'history' && (
            <SessionHistoryView
              onSelectSession={handleSelectSession}
              onViewReport={(session) => {
                handleSelectSession(session);
                updateActiveTab('assessment');
              }}
              currentSessionId={currentSession?.id}
              currentUser={currentUser}
            />
          )}

          {/* Instructor Studio: Strictly rendered for teacher role only */}
          {activeTab === 'instructor' && currentUser.role === 'teacher' && (
            <InstructorDashboardView
              onSelectSession={handleSelectSession}
              currentUser={currentUser}
            />
          )}
        </ErrorBoundary>
      </main>

      <footer className="py-4 border-t border-slate-200 bg-white text-center text-xs text-slate-500 font-mono flex items-center justify-center gap-4">
        <span>DeepMisconception &bull; AI-Assisted Code Comprehension Verification</span>
        <span className="text-slate-300">&bull;</span>
        <span className="text-slate-600 capitalize font-medium">Logged in as {currentUser.role}: {currentUser.name}</span>
      </footer>
    </div>
  );
};

export default App;
