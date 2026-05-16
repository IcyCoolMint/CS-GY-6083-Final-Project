# Snickr - Team Communication Platform

A Flask-based web application for team communication with workspaces, channels, and messaging.

## Features

- User authentication (signup/login/logout)
- Create and manage workspaces
- Create and manage channels (public, private, direct)
- Post and view messages
- Search messages by keyword
- Invite users to workspaces
- Admin management of workspaces
- Workspace and channel membership tracking
- SQL injection prevention (prepared statements)
- XSS prevention (output sanitization)
- Session management
- Responsive design

## Prerequisites

- Python 3.8 or higher
- PostgreSQL 12 or higher (with existing snickr database and tables)
- pip (Python package manager)

## Installation

### 1. Download Files

Download all the files:
- Python files: `app.py`, `database.py`, `auth.py`, `config.py`, `utils.py`
- HTML templates: Place in a `templates/` folder
- Static files: CSS in `static/css/style.css`, JS in `static/js/main.js`
- Configuration: `.env.example`, `requirements.txt`

### 2. Create Project Structure

```
snickr/
├── app.py
├── database.py
├── auth.py
├── config.py
├── utils.py
├── requirements.txt
├── .env
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── register.html
│   ├── dashboard.html
│   ├── create_workspace.html
│   ├── workspace.html
│   ├── create_channel.html
│   ├── channel.html
│   ├── search_results.html
│   ├── 404.html
│   └── 500.html
│
└── static/
    ├── css/
    │   └── style.css
    └── js/
        └── main.js
```

### 3. Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
venv\Scripts\activate
# macOS/Linux:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 4. Configure Database

Create `.env` file (copy from `.env.example`):

```
DB_HOST=localhost
DB_PORT=5432
DB_NAME=your_database_name
DB_USER=your_database_user
DB_PASSWORD=your_database_password

SECRET_KEY=your_secret_key_here
```

Replace with your PostgreSQL credentials.

### 5. Verify Database Tables

Ensure your PostgreSQL database has these tables:
- Users
- Workspace
- Channel
- Message
- Invitation
- WorkspaceMembership
- ChannelMembership

The application expects these tables to already exist.

Otherwise use the following SQL code to create the tables:
```sql
CREATE TYPE ChannelTypeEnum AS ENUM ('public', 'private', 'direct');

CREATE TABLE Users (
    UserID SERIAL PRIMARY KEY,
    Email VARCHAR(255) UNIQUE NOT NULL,
    Username VARCHAR(255) UNIQUE NOT NULL,
    Password VARCHAR(255) NOT NULL,
    TimestampCreated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Workspace (
    WorkspaceID SERIAL PRIMARY KEY,
    CreatorID INTEGER NOT NULL REFERENCES Users(UserID),
    Name VARCHAR(255) NOT NULL,
    Description VARCHAR(1000),
    TimestampCreated TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE Channel (
    WorkspaceID INTEGER NOT NULL REFERENCES Workspace(WorkspaceID),
    ChannelName VARCHAR(255) NOT NULL,
    CreatorID INTEGER NOT NULL REFERENCES Users(UserID),
    ChannelType ChannelTypeEnum NOT NULL,
    Description VARCHAR(1000),
    TimestampCreated TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (WorkspaceID, ChannelName)
);

CREATE TABLE Message (
    WorkspaceID INTEGER NOT NULL,
    ChannelName VARCHAR(255) NOT NULL,
    TimestampCreated TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    UserID INTEGER NOT NULL REFERENCES Users(UserID),
    Body VARCHAR(2000) NOT NULL,
    PRIMARY KEY (WorkspaceID, ChannelName, TimestampCreated, UserID),
    FOREIGN KEY (WorkspaceID, ChannelName) REFERENCES Channel(WorkspaceID, ChannelName)
);

CREATE TABLE Invitation (
    SenderUserID INTEGER NOT NULL REFERENCES Users(UserID),
    WorkspaceID INTEGER NOT NULL REFERENCES Workspace(WorkspaceID),
    Email VARCHAR(255) NOT NULL,
    TimestampSent TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (SenderUserID, WorkspaceID, Email, TimestampSent)
);

CREATE TABLE WorkspaceMembership (
    UserID INTEGER NOT NULL REFERENCES Users(UserID),
    WorkspaceID INTEGER NOT NULL REFERENCES Workspace(WorkspaceID),
    Nickname VARCHAR(255),
    IsAdmin BOOLEAN DEFAULT FALSE,
    TimestampJoined TIMESTAMP,
    InvitedbyUserID INTEGER REFERENCES Users(UserID),
    PRIMARY KEY (UserID, WorkspaceID)
);

CREATE TABLE ChannelMembership (
    UserID INTEGER NOT NULL REFERENCES Users(UserID),
    WorkspaceID INTEGER NOT NULL,
    ChannelName VARCHAR(255) NOT NULL,
    InvitedByUserID INTEGER REFERENCES Users(UserID),
    TimestampInvited TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    TimestampJoined TIMESTAMP,
    PRIMARY KEY (UserID, WorkspaceID, ChannelName),
    FOREIGN KEY (WorkspaceID, ChannelName) REFERENCES Channel(WorkspaceID, ChannelName)
);

```

### 6. Run Application

```bash
# Make sure virtual environment is activated
python app.py

# Output should show:
# Running on http://127.0.0.1:5000/
```

### 7. Open in Browser

Visit: **http://localhost:5000**

## Usage

### Register & Login
1. Click "Register"
2. Enter email, username, password
3. Password requirements: 8+ chars, uppercase, lowercase, numbers
4. Login with credentials

### Create Workspace
1. Click "New Workspace"
2. Enter name and description
3. You become the admin automatically

### Create Channel
1. Open workspace
2. Click "New Channel"
3. Choose type: public, private, or direct
4. You're added to the channel

### Post Message
1. Open a channel
2. Type message in text area
3. Click "Send Message"

### Invite Users
1. As workspace admin, click "Invite"
2. Enter email address
3. User can join when they register

### Search Messages
1. Use search form to find messages
2. Search across accessible channels
3. Results show matching messages

## Security Features

### SQL Injection Prevention
-All queries use prepared statements with parameter binding
-User input never directly concatenated into SQL
-Example: `Database.execute_query(query, (param,))`

### XSS Prevention
-All user output HTML-escaped
-Message bodies sanitized
-Input validation on all forms

### Password Security
-Hashed with PBKDF2:SHA256
-Passwords never stored in plain text
-Validation: 8+ chars, mixed case, numbers

### Session Security
-HTTP-only cookies (not accessible by JavaScript)
-24-hour session timeout
-CSRF protection ready (can be added)

## File Descriptions

### Python Files

**app.py**
- Main Flask application
- Route handlers for all pages
- Database initialization
- Error handlers
- API endpoints

**database.py**
- Database connection pool
- Prepared statement execution
- High-level query functions
- Transaction handling

**auth.py**
- User registration and validation
- Password hashing and verification
- Login authentication
- Email/username/password validation

**config.py**
- Configuration management
- Database settings
- Flask settings
- Development/production profiles

**utils.py**
- HTML sanitization (XSS prevention)
- Input validation and cleaning
- Session management
- Helper functions

### Templates

- **base.html** - Navigation and layout
- **login.html** - User login
- **register.html** - User registration
- **dashboard.html** - Workspace list
- **workspace.html** - Workspace view
- **channel.html** - Channel messaging
- **create_workspace.html** - New workspace form
- **create_channel.html** - New channel form
- **search_results.html** - Message search
- **404.html** - Error page
- **500.html** - Error page

### Static Files

- **style.css** - Responsive design (400+ lines)
- **main.js** - Client-side functionality (200+ lines)

## Troubleshooting

### "Database connection refused"
- Check PostgreSQL is running
- Verify credentials in `.env`
- Check database name is correct

### "ModuleNotFoundError: No module named 'flask'"
- Activate virtual environment first
- Run `pip install -r requirements.txt`

### "Port 5000 already in use"
- Change port in app.py: `app.run(port=5001)`
- Or kill process using port

### "Table 'Users' does not exist"
- Verify database and tables exist in PostgreSQL
- Check database connection credentials

### "No such file: templates"
- Ensure templates folder exists
- All HTML files must be in templates/ folder
- Static files in static/css/ and static/js/

## API Routes

### Authentication
```
POST   /register              Register new user
POST   /login                 User login
GET    /logout                User logout
```

### Workspaces
```
GET    /dashboard             View user's workspaces
GET    /workspace/create      Create workspace form
POST   /workspace/create      Create workspace
GET    /workspace/<id>        View workspace
POST   /workspace/<id>/invite Send invitation
```

### Channels
```
GET    /workspace/<id>/channel/create             Create channel form
POST   /workspace/<id>/channel/create             Create channel
GET    /workspace/<id>/channel/<name>             View channel
POST   /workspace/<id>/channel/<name>/message     Post message
```

### Search & API
```
GET    /search?q=keyword           Search messages
GET    /api/user                   Get user info
GET    /api/workspace/<id>/members Get members
```

## Testing

### Test Registration
1. Register with email: test@example.com
2. Username: testuser
3. Password: Test123456
4. Should redirect to login

### Test Workspace
1. Create workspace "Test"
2. Should appear on dashboard
3. You should be listed as admin

### Test Channel
1. Create public channel "general"
2. Should appear in workspace
3. Should be able to post messages

### Test Security - XSS
1. Try posting: `<script>alert('xss')</script>`
2. Should display as text, not execute script

### Test Search
1. Post message with keyword
2. Search for keyword
3. Message should appear in results


## Project

This project is part of NYU Tandon's CS-GY-6083 course.

## Created

April 2026 - DBMS Project Phase II
