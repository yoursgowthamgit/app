import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API, toast } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Calendar, LogOut, Clock, MapPin, BookOpen } from 'lucide-react';

const FacultyDashboard = () => {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [schedule, setSchedule] = useState({ faculty: null, classes: [] });
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    const userData = JSON.parse(localStorage.getItem('user'));
    setUser(userData);
    fetchSchedule();
  }, []);

  const fetchSchedule = async () => {
    try {
      const response = await axios.get(`${API}/faculty/my-schedule`);
      setSchedule(response.data);
    } catch (error) {
      toast.error('Failed to load schedule');
    } finally {
      setLoading(false);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/');
  };

  const groupByDay = () => {
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    const grouped = {};
    days.forEach(day => { grouped[day] = []; });
    
    schedule.classes.forEach(cls => {
      if (grouped[cls.day]) {
        grouped[cls.day].push(cls);
      }
    });
    
    // Sort by period
    Object.keys(grouped).forEach(day => {
      grouped[day].sort((a, b) => a.period - b.period);
    });
    
    return grouped;
  };

  if (loading) {
    return (
      <div className="min-h-screen bg-gray-50 flex items-center justify-center">
        <div className="text-center">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mx-auto"></div>
          <p className="mt-4 text-gray-600">Loading schedule...</p>
        </div>
      </div>
    );
  }

  const groupedClasses = groupByDay();

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <Calendar className="h-8 w-8 text-blue-600" />
              <div>
                <div className="text-xl font-bold text-gray-900">Faculty Dashboard</div>
                <div className="text-xs text-gray-500">{user?.name}</div>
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
        {/* Stats */}
        <div className="grid md:grid-cols-3 gap-6 mb-8">
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center space-x-3">
                <div className="bg-blue-100 p-3 rounded-lg">
                  <BookOpen className="h-6 w-6 text-blue-600" />
                </div>
                <div>
                  <div className="text-2xl font-bold">{schedule.classes.length}</div>
                  <div className="text-sm text-gray-600">Total Classes</div>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center space-x-3">
                <div className="bg-green-100 p-3 rounded-lg">
                  <Clock className="h-6 w-6 text-green-600" />
                </div>
                <div>
                  <div className="text-2xl font-bold">{schedule.classes.length}</div>
                  <div className="text-sm text-gray-600">Hours/Week</div>
                </div>
              </div>
            </CardContent>
          </Card>
          
          <Card>
            <CardContent className="pt-6">
              <div className="flex items-center space-x-3">
                <div className="bg-purple-100 p-3 rounded-lg">
                  <MapPin className="h-6 w-6 text-purple-600" />
                </div>
                <div>
                  <div className="text-2xl font-bold">{schedule.faculty?.department}</div>
                  <div className="text-sm text-gray-600">Department</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        {/* Weekly Schedule */}
        <Card>
          <CardHeader>
            <CardTitle>My Weekly Schedule</CardTitle>
            <CardDescription>Your assigned classes for the week</CardDescription>
          </CardHeader>
          <CardContent>
            {schedule.classes.length === 0 ? (
              <div className="text-center py-12">
                <Calendar className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                <p className="text-gray-600">No classes assigned yet</p>
              </div>
            ) : (
              <div className="space-y-6">
                {Object.entries(groupedClasses).map(([day, classes]) => (
                  <div key={day}>
                    <h3 className="font-semibold text-lg mb-3 text-gray-900">{day}</h3>
                    {classes.length === 0 ? (
                      <p className="text-gray-500 text-sm ml-4">No classes</p>
                    ) : (
                      <div className="space-y-2">
                        {classes.map((cls, idx) => (
                          <div
                            key={idx}
                            className="bg-gradient-to-r from-blue-50 to-indigo-50 p-4 rounded-lg border border-blue-100 hover:shadow-md transition-shadow"
                            data-testid={`class-${day}-${cls.period}`}
                          >
                            <div className="flex justify-between items-start">
                              <div className="space-y-1">
                                <div className="flex items-center space-x-3">
                                  <span className="bg-blue-600 text-white px-3 py-1 rounded-full text-sm font-semibold">
                                    Period {cls.period}
                                  </span>
                                  <span className="text-sm text-gray-600">{cls.time_slot}</span>
                                </div>
                                <div className="font-semibold text-lg text-gray-900">
                                  {cls.course_name} ({cls.course_code})
                                </div>
                                <div className="text-sm text-gray-600">
                                  {cls.department} | Semester {cls.semester} | Section {cls.section}
                                </div>
                              </div>
                              <div className="text-right">
                                <div className="flex items-center text-sm text-gray-600">
                                  <MapPin className="h-4 w-4 mr-1" />
                                  {cls.classroom_name}
                                </div>
                              </div>
                            </div>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
};

export default FacultyDashboard;