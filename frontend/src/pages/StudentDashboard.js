import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API, toast } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Calendar, LogOut, Download, Clock, MapPin, User } from 'lucide-react';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';

const StudentDashboard = () => {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [timetables, setTimetables] = useState([]);
  const [selectedTimetable, setSelectedTimetable] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const userData = JSON.parse(localStorage.getItem('user'));
    setUser(userData);
    fetchTimetables();
  }, []);

  const fetchTimetables = async () => {
    try {
      const response = await axios.get(`${API}/timetables`);
      setTimetables(response.data.filter(tt => tt.status === 'published'));
      if (response.data.length > 0) {
        setSelectedTimetable(response.data[0]);
      }
    } catch (error) {
      toast.error('Failed to load timetables');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/');
  };

  const renderTimetableGrid = () => {
    if (!selectedTimetable) return null;
    
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    const periods = [1, 2, 3, 4, 5, 6, 7, 8];
    
    const grid = {};
    selectedTimetable.entries.forEach(entry => {
      const key = `${entry.day}-${entry.period}`;
      grid[key] = entry;
    });

    return (
      <div className="timetable-grid overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-gradient-to-r from-blue-50 to-indigo-50">
              <th className="border border-blue-200 p-3 text-left font-semibold text-gray-900">Period</th>
              {days.map(day => (
                <th key={day} className="border border-blue-200 p-3 text-left font-semibold text-gray-900">{day}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {periods.map(period => (
              <tr key={period} className="hover:bg-gray-50">
                <td className="border border-gray-200 p-3 font-medium bg-gray-50">
                  <div className="font-semibold">Period {period}</div>
                  <div className="text-xs text-gray-500">{`${8 + period}:00`}</div>
                </td>
                {days.map(day => {
                  const entry = grid[`${day}-${period}`];
                  return (
                    <td key={`${day}-${period}`} className="border border-gray-200 p-2" data-testid={`cell-${day}-${period}`}>
                      {entry ? (
                        <div className="timetable-entry space-y-1">
                          <div className="font-semibold">{entry.course_code}</div>
                          <div className="text-xs opacity-90 flex items-center">
                            <User className="h-3 w-3 mr-1" />
                            {entry.faculty_name}
                          </div>
                          <div className="text-xs opacity-75 flex items-center">
                            <MapPin className="h-3 w-3 mr-1" />
                            {entry.classroom_name}
                          </div>
                        </div>
                      ) : (
                        <div className="text-gray-400 text-sm text-center">-</div>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading timetable...</p>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <Calendar className="h-8 w-8 text-blue-600" />
              <div>
                <div className="text-xl font-bold text-gray-900">Student Dashboard</div>
                <div className="text-xs text-gray-500">{user?.name} | {user?.department}</div>
              </div>
            </div>
            <Button variant="outline" onClick={handleLogout} data-testid="logout-btn">
              <LogOut className="h-4 w-4 mr-2" />
              Logout
            </Button>
          </div>
        </div>
      </nav>

      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {timetables.length === 0 ? (
          <Card>
            <CardContent className="py-12 text-center">
              <Calendar className="h-16 w-16 mx-auto text-gray-400 mb-4" />
              <h3 className="text-lg font-semibold text-gray-900 mb-2">No Timetables Available</h3>
              <p className="text-gray-600">Your department hasn't published any timetables yet</p>
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-6">
            {/* Timetable Selector */}
            <Card>
              <CardHeader>
                <div className="flex justify-between items-center">
                  <div>
                    <CardTitle>My Timetable</CardTitle>
                    <CardDescription>View your class schedule</CardDescription>
                  </div>
                  {timetables.length > 1 && (
                    <Select
                      value={selectedTimetable?.id}
                      onValueChange={(id) => setSelectedTimetable(timetables.find(tt => tt.id === id))}
                    >
                      <SelectTrigger className="w-64" data-testid="timetable-selector">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {timetables.map(tt => (
                          <SelectItem key={tt.id} value={tt.id}>
                            {tt.name}
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  )}
                </div>
              </CardHeader>
            </Card>

            {/* Timetable Info */}
            {selectedTimetable && (
              <Card>
                <CardHeader>
                  <div className="flex justify-between items-start">
                    <div>
                      <CardTitle>{selectedTimetable.name}</CardTitle>
                      <CardDescription>
                        {selectedTimetable.department} | Semester {selectedTimetable.semester} | Section {selectedTimetable.section}
                      </CardDescription>
                    </div>
                  </div>
                </CardHeader>
                <CardContent>
                  <div className="mb-6 flex items-center space-x-4 text-sm text-gray-600">
                    <div className="flex items-center">
                      <Clock className="h-4 w-4 mr-2" />
                      {selectedTimetable.entries?.length || 0} classes per week
                    </div>
                  </div>
                  
                  {renderTimetableGrid()}
                </CardContent>
              </Card>
            )}
          </div>
        )}
      </div>
    </div>
  );
};

export default StudentDashboard;