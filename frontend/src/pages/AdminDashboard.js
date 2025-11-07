import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { API, toast } from '@/App';
import { Button } from '@/components/ui/button';
import { Card, CardContent, CardDescription, CardHeader, CardTitle } from '@/components/ui/card';
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs';
import { Input } from '@/components/ui/input';
import { Label } from '@/components/ui/label';
import { Select, SelectContent, SelectItem, SelectTrigger, SelectValue } from '@/components/ui/select';
import { Calendar, Upload, FileText, Users, LogOut, Sparkles, Trash2, Eye } from 'lucide-react';
import { Dialog, DialogContent, DialogDescription, DialogHeader, DialogTitle } from '@/components/ui/dialog';

const AdminDashboard = () => {
  const navigate = useNavigate();
  const [user, setUser] = useState(null);
  const [timetables, setTimetables] = useState([]);
  const [courses, setCourses] = useState([]);
  const [faculty, setFaculty] = useState([]);
  const [classrooms, setClassrooms] = useState([]);
  const [loading, setLoading] = useState(false);
  const [viewTimetable, setViewTimetable] = useState(null);
  
  const [generateForm, setGenerateForm] = useState({
    name: '',
    department: '',
    semester: '1',
    section: ''
  });

  useEffect(() => {
    const userData = JSON.parse(localStorage.getItem('user'));
    setUser(userData);
    fetchData();
  }, []);

  const fetchData = async () => {
    try {
      const [ttRes, courseRes, facultyRes, classRes] = await Promise.all([
        axios.get(`${API}/timetables`),
        axios.get(`${API}/courses`),
        axios.get(`${API}/faculty`),
        axios.get(`${API}/classrooms`)
      ]);
      setTimetables(ttRes.data);
      setCourses(courseRes.data);
      setFaculty(facultyRes.data);
      setClassrooms(classRes.data);
    } catch (error) {
      console.error('Error fetching data:', error);
    }
  };

  const handleLogout = () => {
    localStorage.removeItem('token');
    localStorage.removeItem('user');
    navigate('/');
  };

  const handleFileUpload = async (type, file) => {
    const formData = new FormData();
    formData.append('file', file);
    
    setLoading(true);
    try {
      await axios.post(`${API}/${type}/upload`, formData, {
        headers: { 'Content-Type': 'multipart/form-data' }
      });
      toast.success(`${type} uploaded successfully!`);
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || `Failed to upload ${type}`);
    } finally {
      setLoading(false);
    }
  };

  const generateTimetable = async () => {
    if (!generateForm.name || !generateForm.department || !generateForm.section) {
      toast.error('Please fill all fields');
      return;
    }
    
    setLoading(true);
    try {
      await axios.post(`${API}/timetables/generate`, generateForm);
      toast.success('Timetable generated successfully!');
      setGenerateForm({ name: '', department: '', semester: '1', section: '' });
      fetchData();
    } catch (error) {
      toast.error(error.response?.data?.detail || 'Failed to generate timetable');
    } finally {
      setLoading(false);
    }
  };

  const publishTimetable = async (id) => {
    try {
      await axios.put(`${API}/timetables/${id}/publish`);
      toast.success('Timetable published!');
      fetchData();
    } catch (error) {
      toast.error('Failed to publish timetable');
    }
  };

  const deleteTimetable = async (id) => {
    if (!window.confirm('Are you sure you want to delete this timetable?')) return;
    
    try {
      await axios.delete(`${API}/timetables/${id}`);
      toast.success('Timetable deleted!');
      fetchData();
    } catch (error) {
      toast.error('Failed to delete timetable');
    }
  };

  const viewTimetableDetails = async (id) => {
    try {
      const response = await axios.get(`${API}/timetables/${id}`);
      setViewTimetable(response.data);
    } catch (error) {
      toast.error('Failed to load timetable');
    }
  };

  const renderTimetableGrid = (timetable) => {
    const days = ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday'];
    const periods = [1, 2, 3, 4, 5, 6, 7, 8];
    
    // Group entries by day and period
    const grid = {};
    timetable.entries.forEach(entry => {
      const key = `${entry.day}-${entry.period}`;
      grid[key] = entry;
    });

    return (
      <div className="timetable-grid overflow-x-auto">
        <table className="w-full border-collapse">
          <thead>
            <tr className="bg-gray-50">
              <th className="border p-3 text-left font-semibold">Period</th>
              {days.map(day => (
                <th key={day} className="border p-3 text-left font-semibold">{day}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {periods.map(period => (
              <tr key={period}>
                <td className="border p-3 font-medium bg-gray-50">
                  Period {period}
                  <div className="text-xs text-gray-500">{`${8 + period}:00`}</div>
                </td>
                {days.map(day => {
                  const entry = grid[`${day}-${period}`];
                  return (
                    <td key={`${day}-${period}`} className="border p-2">
                      {entry ? (
                        <div className="timetable-entry">
                          <div className="font-semibold text-sm">{entry.course_code}</div>
                          <div className="text-xs opacity-90">{entry.faculty_name}</div>
                          <div className="text-xs opacity-75">{entry.classroom_name}</div>
                        </div>
                      ) : (
                        <div className="text-gray-400 text-sm">Free</div>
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

  return (
    <div className="min-h-screen bg-gray-50">
      {/* Header */}
      <nav className="bg-white border-b border-gray-200">
        <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
          <div className="flex justify-between items-center h-16">
            <div className="flex items-center space-x-3">
              <Calendar className="h-8 w-8 text-blue-600" />
              <div>
                <div className="text-xl font-bold text-gray-900">ATGS Admin</div>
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
        <Tabs defaultValue="generate" className="space-y-6">
          <TabsList className="grid w-full grid-cols-3">
            <TabsTrigger value="generate" data-testid="tab-generate">
              <Sparkles className="h-4 w-4 mr-2" />
              Generate
            </TabsTrigger>
            <TabsTrigger value="upload" data-testid="tab-upload">
              <Upload className="h-4 w-4 mr-2" />
              Upload Data
            </TabsTrigger>
            <TabsTrigger value="timetables" data-testid="tab-timetables">
              <FileText className="h-4 w-4 mr-2" />
              Timetables
            </TabsTrigger>
          </TabsList>

          {/* Generate Tab */}
          <TabsContent value="generate">
            <Card>
              <CardHeader>
                <CardTitle>Generate Timetable</CardTitle>
                <CardDescription>Create an automated timetable for a department section</CardDescription>
              </CardHeader>
              <CardContent className="space-y-4">
                <div className="grid md:grid-cols-2 gap-4">
                  <div className="space-y-2">
                    <Label>Timetable Name</Label>
                    <Input
                      placeholder="e.g., CSE 2024-25 Sem 1"
                      value={generateForm.name}
                      onChange={(e) => setGenerateForm({...generateForm, name: e.target.value})}
                      data-testid="generate-name-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Department</Label>
                    <Input
                      placeholder="e.g., Computer Science"
                      value={generateForm.department}
                      onChange={(e) => setGenerateForm({...generateForm, department: e.target.value})}
                      data-testid="generate-department-input"
                    />
                  </div>
                  <div className="space-y-2">
                    <Label>Semester</Label>
                    <Select
                      value={generateForm.semester}
                      onValueChange={(value) => setGenerateForm({...generateForm, semester: value})}
                    >
                      <SelectTrigger data-testid="generate-semester-select">
                        <SelectValue />
                      </SelectTrigger>
                      <SelectContent>
                        {[1,2,3,4,5,6,7,8].map(sem => (
                          <SelectItem key={sem} value={String(sem)}>Semester {sem}</SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                  </div>
                  <div className="space-y-2">
                    <Label>Section</Label>
                    <Input
                      placeholder="e.g., A"
                      value={generateForm.section}
                      onChange={(e) => setGenerateForm({...generateForm, section: e.target.value})}
                      data-testid="generate-section-input"
                    />
                  </div>
                </div>
                
                <div className="bg-blue-50 p-4 rounded-lg">
                  <p className="text-sm text-blue-900">
                    <strong>Data Ready:</strong> {courses.length} courses, {faculty.length} faculty, {classrooms.length} classrooms
                  </p>
                </div>
                
                <Button
                  onClick={generateTimetable}
                  disabled={loading}
                  className="w-full"
                  data-testid="generate-timetable-btn"
                >
                  {loading ? 'Generating...' : 'Generate Timetable'}
                </Button>
              </CardContent>
            </Card>
          </TabsContent>

          {/* Upload Tab */}
          <TabsContent value="upload">
            <div className="grid md:grid-cols-3 gap-6">
              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <FileText className="h-5 w-5 mr-2" />
                    Courses
                  </CardTitle>
                  <CardDescription>Upload course data (CSV)</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="text-sm text-gray-600">
                      <strong>Required columns:</strong> name, code, department, semester, section, credits, type, hours_per_week
                    </div>
                    <Input
                      type="file"
                      accept=".csv"
                      onChange={(e) => e.target.files[0] && handleFileUpload('courses', e.target.files[0])}
                      data-testid="upload-courses-input"
                    />
                    <div className="text-sm text-blue-600">{courses.length} courses loaded</div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Users className="h-5 w-5 mr-2" />
                    Faculty
                  </CardTitle>
                  <CardDescription>Upload faculty data (CSV)</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="text-sm text-gray-600">
                      <strong>Required columns:</strong> name, email, department, max_hours_per_week
                    </div>
                    <Input
                      type="file"
                      accept=".csv"
                      onChange={(e) => e.target.files[0] && handleFileUpload('faculty', e.target.files[0])}
                      data-testid="upload-faculty-input"
                    />
                    <div className="text-sm text-blue-600">{faculty.length} faculty loaded</div>
                  </div>
                </CardContent>
              </Card>

              <Card>
                <CardHeader>
                  <CardTitle className="flex items-center">
                    <Calendar className="h-5 w-5 mr-2" />
                    Classrooms
                  </CardTitle>
                  <CardDescription>Upload classroom data (CSV)</CardDescription>
                </CardHeader>
                <CardContent>
                  <div className="space-y-4">
                    <div className="text-sm text-gray-600">
                      <strong>Required columns:</strong> name, room_number, capacity, type
                    </div>
                    <Input
                      type="file"
                      accept=".csv"
                      onChange={(e) => e.target.files[0] && handleFileUpload('classrooms', e.target.files[0])}
                      data-testid="upload-classrooms-input"
                    />
                    <div className="text-sm text-blue-600">{classrooms.length} classrooms loaded</div>
                  </div>
                </CardContent>
              </Card>
            </div>
          </TabsContent>

          {/* Timetables Tab */}
          <TabsContent value="timetables">
            <div className="space-y-4">
              {timetables.length === 0 ? (
                <Card>
                  <CardContent className="py-12 text-center">
                    <FileText className="h-12 w-12 mx-auto text-gray-400 mb-4" />
                    <p className="text-gray-600">No timetables generated yet</p>
                  </CardContent>
                </Card>
              ) : (
                timetables.map(tt => (
                  <Card key={tt.id}>
                    <CardHeader>
                      <div className="flex justify-between items-start">
                        <div>
                          <CardTitle>{tt.name}</CardTitle>
                          <CardDescription>
                            {tt.department} | Semester {tt.semester} | Section {tt.section}
                          </CardDescription>
                        </div>
                        <div className="flex space-x-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => viewTimetableDetails(tt.id)}
                            data-testid={`view-timetable-${tt.id}`}
                          >
                            <Eye className="h-4 w-4" />
                          </Button>
                          {tt.status === 'draft' && (
                            <Button
                              size="sm"
                              onClick={() => publishTimetable(tt.id)}
                              data-testid={`publish-timetable-${tt.id}`}
                            >
                              Publish
                            </Button>
                          )}
                          <Button
                            variant="destructive"
                            size="sm"
                            onClick={() => deleteTimetable(tt.id)}
                            data-testid={`delete-timetable-${tt.id}`}
                          >
                            <Trash2 className="h-4 w-4" />
                          </Button>
                        </div>
                      </div>
                    </CardHeader>
                    <CardContent>
                      <div className="flex space-x-4 text-sm">
                        <span className={`px-3 py-1 rounded-full ${tt.status === 'published' ? 'bg-green-100 text-green-800' : 'bg-yellow-100 text-yellow-800'}`}>
                          {tt.status}
                        </span>
                        <span className="text-gray-600">{tt.entries?.length || 0} classes scheduled</span>
                      </div>
                    </CardContent>
                  </Card>
                ))
              )}
            </div>
          </TabsContent>
        </Tabs>
      </div>

      {/* View Timetable Dialog */}
      <Dialog open={!!viewTimetable} onOpenChange={() => setViewTimetable(null)}>
        <DialogContent className="max-w-6xl max-h-[90vh] overflow-y-auto">
          <DialogHeader>
            <DialogTitle>{viewTimetable?.name}</DialogTitle>
            <DialogDescription>
              {viewTimetable?.department} | Semester {viewTimetable?.semester} | Section {viewTimetable?.section}
            </DialogDescription>
          </DialogHeader>
          {viewTimetable && renderTimetableGrid(viewTimetable)}
        </DialogContent>
      </Dialog>
    </div>
  );
};

export default AdminDashboard;