import psycopg2
from psycopg2 import pool, sql
from datetime import datetime
import logging

logger = logging.getLogger(__name__)

class Database:
    """Database connection pool and query execution"""
    
    _connection_pool = None
    
    @classmethod
    def initialize(cls, db_host, db_port, db_name, db_user, db_password):
        """Initialize connection pool"""
        try:
            cls._connection_pool = psycopg2.pool.SimpleConnectionPool(
                1, 20,
                host=db_host,
                port=db_port,
                database=db_name,
                user=db_user,
                password=db_password
            )
            logger.info("Database connection pool initialized successfully")
        except psycopg2.Error as e:
            logger.error(f"Failed to initialize connection pool: {e}")
            raise
    
    @classmethod
    def get_connection(cls):
        """Get a connection from the pool"""
        if cls._connection_pool is None:
            raise Exception("Database not initialized. Call initialize() first.")
        return cls._connection_pool.getconn()
    
    @classmethod
    def return_connection(cls, conn):
        """Return a connection to the pool"""
        if cls._connection_pool:
            cls._connection_pool.putconn(conn)
    
    @classmethod
    def close_all(cls):
        """Close all connections in the pool"""
        if cls._connection_pool:
            cls._connection_pool.closeall()
    
    @classmethod
    def execute_query(cls, query, params=None, fetch_one=False):
        """
        Execute a SELECT query with prepared statements
        
        Args:
            query: SQL query string
            params: Tuple of parameters for prepared statement
            fetch_one: If True, return single row; if False, return all rows
        
        Returns:
            Query result (dict or list of dicts)
        """
        conn = None
        try:
            conn = cls.get_connection()
            with conn.cursor() as cur:
                cur.execute(query, params)
                
                if fetch_one:
                    result = cur.fetchone()
                    return cls._row_to_dict(cur, result) if result else None
                else:
                    results = cur.fetchall()
                    return [cls._row_to_dict(cur, row) for row in results]
        except psycopg2.Error as e:
            logger.error(f"Query execution error: {e}")
            raise
        finally:
            if conn:
                cls.return_connection(conn)
    
    @classmethod
    def execute_insert(cls, query, params=None, return_id=False):
        """
        Execute INSERT query and optionally return generated ID
        
        Args:
            query: SQL INSERT query string
            params: Tuple of parameters
            return_id: If True, return the last inserted ID
        
        Returns:
            Last inserted ID if return_id=True, else None
        """
        conn = None
        try:
            conn = cls.get_connection()
            with conn.cursor() as cur:
                cur.execute(query, params)
                
                if return_id:
                    # Fetch the last inserted ID
                    cur.execute("SELECT lastval()")
                    result = cur.fetchone()
                    conn.commit()
                    return result[0] if result else None
                else:
                    conn.commit()
                    return None
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Insert execution error: {e}")
            raise
        finally:
            if conn:
                cls.return_connection(conn)
    
    @classmethod
    def execute_update(cls, query, params=None):
        """
        Execute UPDATE query
        
        Args:
            query: SQL UPDATE query string
            params: Tuple of parameters
        
        Returns:
            Number of rows affected
        """
        conn = None
        try:
            conn = cls.get_connection()
            with conn.cursor() as cur:
                cur.execute(query, params)
                conn.commit()
                return cur.rowcount
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Update execution error: {e}")
            raise
        finally:
            if conn:
                cls.return_connection(conn)
    
    @classmethod
    def execute_delete(cls, query, params=None):
        """
        Execute DELETE query
        
        Args:
            query: SQL DELETE query string
            params: Tuple of parameters
        
        Returns:
            Number of rows deleted
        """
        conn = None
        try:
            conn = cls.get_connection()
            with conn.cursor() as cur:
                cur.execute(query, params)
                conn.commit()
                return cur.rowcount
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Delete execution error: {e}")
            raise
        finally:
            if conn:
                cls.return_connection(conn)
    
    @classmethod
    def execute_transaction(cls, queries):
        """
        Execute multiple queries in a transaction
        
        Args:
            queries: List of (query, params) tuples
        
        Returns:
            True if successful, False otherwise
        """
        conn = None
        try:
            conn = cls.get_connection()
            with conn.cursor() as cur:
                for query, params in queries:
                    cur.execute(query, params)
                conn.commit()
            return True
        except psycopg2.Error as e:
            if conn:
                conn.rollback()
            logger.error(f"Transaction error: {e}")
            raise
        finally:
            if conn:
                cls.return_connection(conn)
    
    @staticmethod
    def _row_to_dict(cursor, row):
        """Convert database row to dictionary using column names"""
        if not row:
            return None
        columns = [desc[0] for desc in cursor.description]
        return dict(zip(columns, row))


# High-level database functions for snickr operations

def create_user(email, username, password_hash):
    """Create a new user account"""
    query = """
    INSERT INTO Users (Email, Username, Password, TimestampCreated)
    VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
    RETURNING UserID
    """
    return Database.execute_insert(query, (email, username, password_hash), return_id=True)


def get_user_by_email(email):
    """Get user by email"""
    query = """
    SELECT UserID, Email, Username, Password, TimestampCreated
    FROM Users WHERE Email = %s
    """
    return Database.execute_query(query, (email,), fetch_one=True)


def get_user_by_username(username):
    """Get user by username"""
    query = """
    SELECT UserID, Email, Username, Password, TimestampCreated
    FROM Users WHERE Username = %s
    """
    return Database.execute_query(query, (username,), fetch_one=True)


def get_user_by_id(user_id):
    """Get user by ID"""
    query = """
    SELECT UserID, Email, Username, TimestampCreated
    FROM Users WHERE UserID = %s
    """
    return Database.execute_query(query, (user_id,), fetch_one=True)


def create_workspace(creator_id, name, description):
    """Create a new workspace"""
    query = """
    INSERT INTO Workspace (CreatorID, Name, Description, TimestampCreated)
    VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
    RETURNING WorkspaceID
    """
    workspace_id = Database.execute_insert(query, (creator_id, name, description), return_id=True)
    
    # Add creator as admin
    if workspace_id:
        add_workspace_membership(creator_id, workspace_id, creator_id, is_admin=True)
    
    return workspace_id


def get_workspace_by_id(workspace_id):
    """Get workspace by ID"""
    query = """
    SELECT W.WorkspaceID, W.CreatorID, W.Name, W.Description, W.TimestampCreated,
           U.Username as CreatorName
    FROM Workspace W
    JOIN Users U ON W.CreatorID = U.UserID
    WHERE W.WorkspaceID = %s
    """
    return Database.execute_query(query, (workspace_id,), fetch_one=True)


def get_user_workspaces(user_id):
    """Get all workspaces a user is a member of"""
    query = """
    SELECT W.WorkspaceID, W.Name, W.Description, W.TimestampCreated,
           WM.Nickname, WM.IsAdmin, WM.TimestampJoined
    FROM Workspace W
    JOIN WorkspaceMembership WM ON W.WorkspaceID = WM.WorkspaceID
    WHERE WM.UserID = %s
    ORDER BY W.TimestampCreated DESC
    """
    return Database.execute_query(query, (user_id,))


def add_workspace_membership(user_id, workspace_id, inviter_id, is_admin=False):
    """Add user to workspace"""
    query = """
    INSERT INTO WorkspaceMembership (UserID, WorkspaceID, IsAdmin, TimestampJoined, InvitedbyUserID)
    VALUES (%s, %s, %s, CURRENT_TIMESTAMP, %s)
    ON CONFLICT (UserID, WorkspaceID) DO UPDATE
    SET TimestampJoined = CURRENT_TIMESTAMP
    """
    return Database.execute_insert(query, (user_id, workspace_id, is_admin, inviter_id))


def is_workspace_member(user_id, workspace_id):
    """Check if user is member of workspace"""
    query = """
    SELECT 1 FROM WorkspaceMembership
    WHERE UserID = %s AND WorkspaceID = %s AND TimestampJoined IS NOT NULL
    """
    result = Database.execute_query(query, (user_id, workspace_id), fetch_one=True)
    return result is not None


def is_workspace_admin(user_id, workspace_id):
    """Check if user is admin of workspace"""
    query = """
    SELECT 1 FROM WorkspaceMembership
    WHERE UserID = %s AND WorkspaceID = %s AND IsAdmin = TRUE
    """
    result = Database.execute_query(query, (user_id, workspace_id), fetch_one=True)
    return result is not None


def set_workspace_admin(user_id, workspace_id, is_admin: bool):
    """Promote or demote a user's admin status in a workspace"""
    query = """
    UPDATE WorkspaceMembership
    SET IsAdmin = %s
    WHERE UserID = %s AND WorkspaceID = %s
    """
    return Database.execute_update(query, (is_admin, user_id, workspace_id))


def create_channel(workspace_id, channel_name, creator_id, channel_type, description=""):
    """Create a new channel"""
    query = """
    INSERT INTO Channel (WorkspaceID, ChannelName, CreatorID, ChannelType, Description, TimestampCreated)
    VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
    """
    Database.execute_insert(query, (workspace_id, channel_name, creator_id, channel_type, description))
    return True


def get_workspace_channels(workspace_id):
    """Get all channels in a workspace"""
    query = """
    SELECT C.WorkspaceID, C.ChannelName, C.CreatorID, C.ChannelType, C.Description, C.TimestampCreated,
           U.Username as CreatorName
    FROM Channel C
    JOIN Users U ON C.CreatorID = U.UserID
    WHERE C.WorkspaceID = %s
    ORDER BY C.TimestampCreated ASC
    """
    return Database.execute_query(query, (workspace_id,))


def get_channel(workspace_id, channel_name):
    """Get channel details"""
    query = """
    SELECT C.WorkspaceID, C.ChannelName, C.CreatorID, C.ChannelType, C.Description, C.TimestampCreated,
           U.Username as CreatorName
    FROM Channel C
    JOIN Users U ON C.CreatorID = U.UserID
    WHERE C.WorkspaceID = %s AND C.ChannelName = %s
    """
    return Database.execute_query(query, (workspace_id, channel_name), fetch_one=True)


def add_channel_membership(user_id, workspace_id, channel_name, inviter_id=None):
    """Add user to channel"""
    query = """
    INSERT INTO ChannelMembership (UserID, WorkspaceID, ChannelName, InvitedByUserID, TimestampInvited, TimestampJoined)
    VALUES (%s, %s, %s, %s, CURRENT_TIMESTAMP, CURRENT_TIMESTAMP)
    ON CONFLICT (UserID, WorkspaceID, ChannelName) DO UPDATE
    SET TimestampJoined = CURRENT_TIMESTAMP
    """
    return Database.execute_insert(query, (user_id, workspace_id, channel_name, inviter_id))


def is_channel_member(user_id, workspace_id, channel_name):
    """Check if user is member of channel, auto-add to public channels"""
    # First check if user is member
    query = """
    SELECT 1 FROM ChannelMembership
    WHERE UserID = %s AND WorkspaceID = %s AND ChannelName = %s AND TimestampJoined IS NOT NULL
    """
    result = Database.execute_query(query, (user_id, workspace_id, channel_name), fetch_one=True)
    
    if result:
        return True  # Already a member
    
    # If not a member, check if channel is public and user is workspace member
    query2 = """
    SELECT 1 FROM Channel C
    WHERE C.WorkspaceID = %s AND C.ChannelName = %s AND C.ChannelType = 'public'
    AND EXISTS (
        SELECT 1 FROM WorkspaceMembership WM
        WHERE WM.UserID = %s AND WM.WorkspaceID = %s AND WM.TimestampJoined IS NOT NULL
    )
    """
    
    is_public_and_member = Database.execute_query(query2, (workspace_id, channel_name, user_id, workspace_id), fetch_one=True)
    
    if is_public_and_member:
        # Auto-add user to public channel
        try:
            add_channel_membership(user_id, workspace_id, channel_name)
            return True
        except:
            return False
    
    return False


def post_message(workspace_id, channel_name, user_id, body):
    """Post a message to a channel"""
    query = """
    INSERT INTO Message (WorkspaceID, ChannelName, TimestampCreated, UserID, Body)
    VALUES (%s, %s, CURRENT_TIMESTAMP, %s, %s)
    """
    return Database.execute_insert(query, (workspace_id, channel_name, user_id, body))


def get_channel_messages(workspace_id, channel_name, limit=50, offset=0):
    """Get messages with nicknames from the WorkspaceMembership table"""
    query = """
    SELECT 
        M.WorkspaceID, M.ChannelName, M.TimestampCreated, M.UserID, M.Body,
        WM.Nickname,
        U.Username
    FROM Message M
    JOIN Users U ON M.UserID = U.UserID
    LEFT JOIN WorkspaceMembership WM ON M.UserID = WM.UserID 
                                    AND M.WorkspaceID = WM.WorkspaceID
    WHERE M.WorkspaceID = %s AND M.ChannelName = %s
    ORDER BY M.TimestampCreated ASC
    LIMIT %s OFFSET %s
    """
    return Database.execute_query(query, (workspace_id, channel_name, limit, offset))


def search_messages(user_id, keyword, limit=50):
    """Search messages accessible to user containing keyword"""
    query = """
    SELECT M.WorkspaceID, M.ChannelName, M.TimestampCreated, M.UserID, M.Body,
           U.Username
    FROM Message M
    JOIN Users U ON M.UserID = U.UserID
    JOIN ChannelMembership CM ON M.WorkspaceID = CM.WorkspaceID 
                              AND M.ChannelName = CM.ChannelName
    WHERE CM.UserID = %s 
      AND CM.TimestampJoined IS NOT NULL
      AND M.Body ILIKE %s
    ORDER BY M.TimestampCreated DESC
    LIMIT %s
    """
    search_term = f"%{keyword}%"
    return Database.execute_query(query, (user_id, search_term, limit))


def send_workspace_invitation(sender_id, workspace_id, email):
    """Send workspace invitation to email"""
    query = """
    INSERT INTO Invitation (SenderUserID, WorkspaceID, Email, TimestampSent)
    VALUES (%s, %s, %s, CURRENT_TIMESTAMP)
    """
    return Database.execute_insert(query, (sender_id, workspace_id, email))


def get_workspace_invitations(workspace_id):
    """Get all pending invitations for a workspace"""
    query = """
    SELECT I.SenderUserID, I.WorkspaceID, I.Email, I.TimestampSent,
           U.Username as SenderName
    FROM Invitation I
    JOIN Users U ON I.SenderUserID = U.UserID
    WHERE I.WorkspaceID = %s
    ORDER BY I.TimestampSent DESC
    """
    return Database.execute_query(query, (workspace_id,))


def update_workspace_nickname(user_id, workspace_id, nickname):
    """Update user's nickname in a workspace"""
    query = """
    UPDATE WorkspaceMembership
    SET Nickname = %s
    WHERE UserID = %s AND WorkspaceID = %s
    """
    return Database.execute_update(query, (nickname, user_id, workspace_id))


def get_workspace_membership(user_id, workspace_id):
    """Get user's workspace membership details"""
    query = """
    SELECT UserID, WorkspaceID, Nickname, IsAdmin, TimestampJoined, InvitedbyUserID
    FROM WorkspaceMembership
    WHERE UserID = %s AND WorkspaceID = %s
    """
    return Database.execute_query(query, (user_id, workspace_id), fetch_one=True)


def get_pending_invitations_for_user(email):
    """Get all pending workspace invitations for an email"""
    query = """
    SELECT I.SenderUserID, I.WorkspaceID, I.Email, I.TimestampSent,
           U.Username as SenderName, W.Name as WorkspaceName, W.Description
    FROM Invitation I
    JOIN Users U ON I.SenderUserID = U.UserID
    JOIN Workspace W ON I.WorkspaceID = W.WorkspaceID
    WHERE I.Email = %s
    ORDER BY I.TimestampSent DESC
    """
    return Database.execute_query(query, (email,))


def accept_workspace_invitation(user_id, email, workspace_id):
    """Accept a workspace invitation and add user to workspace"""
    try:
        query1 = """
        INSERT INTO WorkspaceMembership (UserID, WorkspaceID, TimestampJoined, InvitedbyUserID)
        SELECT %s, %s, CURRENT_TIMESTAMP, SenderUserID
        FROM Invitation
        WHERE Email = %s AND WorkspaceID = %s
        ON CONFLICT (UserID, WorkspaceID) DO UPDATE
        SET TimestampJoined = CURRENT_TIMESTAMP
        """
        Database.execute_insert(query1, (user_id, workspace_id, email, workspace_id))
        
        query2 = """
        INSERT INTO ChannelMembership (UserID, WorkspaceID, ChannelName, TimestampJoined)
        SELECT %s, WorkspaceID, ChannelName, CURRENT_TIMESTAMP
        FROM Channel
        WHERE WorkspaceID = %s AND ChannelType = 'public'
        ON CONFLICT (UserID, WorkspaceID, ChannelName) DO NOTHING
        """
        Database.execute_insert(query2, (user_id, workspace_id))
        return True
    except Exception as e:
        logger.error(f"Error accepting invitation: {e}")
        raise


def get_workspace_members(workspace_id, exclude_user_id=None):
    """Get all members of a workspace, optionally excluding one user"""
    if exclude_user_id:
        query = """
        SELECT U.UserID, U.Username, U.Email, WM.Nickname, WM.IsAdmin, WM.TimestampJoined
        FROM WorkspaceMembership WM
        JOIN Users U ON WM.UserID = U.UserID
        WHERE WM.WorkspaceID = %s AND WM.TimestampJoined IS NOT NULL AND U.UserID != %s
        ORDER BY U.Username ASC
        """
        return Database.execute_query(query, (workspace_id, exclude_user_id))
    else:
        query = """
        SELECT U.UserID, U.Username, U.Email, WM.Nickname, WM.IsAdmin, WM.TimestampJoined
        FROM WorkspaceMembership WM
        JOIN Users U ON WM.UserID = U.UserID
        WHERE WM.WorkspaceID = %s AND WM.TimestampJoined IS NOT NULL
        ORDER BY U.Username ASC
        """
        return Database.execute_query(query, (workspace_id,))


def get_or_create_dm_channel(workspace_id, user1_id, user2_id, user1_name, user2_name):
    """Get existing DM channel or create new one between two users"""
    if user1_id < user2_id:
        channel_name = f"dm_{user1_id}_{user2_id}"
    else:
        channel_name = f"dm_{user2_id}_{user1_id}"
    
    query = """
    SELECT WorkspaceID, ChannelName FROM Channel
    WHERE WorkspaceID = %s AND ChannelName = %s
    """
    existing = Database.execute_query(query, (workspace_id, channel_name), fetch_one=True)
    
    if existing:
        return channel_name
    
    create_channel(workspace_id, channel_name, user1_id, 'direct', f'DM between {user1_name} and {user2_name}')
    
    # Add both users to the channel
    add_channel_membership(user1_id, workspace_id, channel_name)
    add_channel_membership(user2_id, workspace_id, channel_name)
    
    return channel_name


def get_invitable_members(workspace_id, channel_name):
    """Get workspace members who are NOT already in the given channel"""
    query = """
    SELECT U.UserID, U.Username, WM.Nickname
    FROM WorkspaceMembership WM
    JOIN Users U ON WM.UserID = U.UserID
    WHERE WM.WorkspaceID = %s
      AND WM.TimestampJoined IS NOT NULL
      AND U.UserID NOT IN (
          SELECT CM.UserID
          FROM ChannelMembership CM
          WHERE CM.WorkspaceID = %s
            AND CM.ChannelName = %s
            AND CM.TimestampJoined IS NOT NULL
      )
    ORDER BY U.Username ASC
    """
    return Database.execute_query(query, (workspace_id, workspace_id, channel_name))

def get_channel_members(workspace_id, channel_name):
    query = """
        SELECT 
            U.Username AS username, 
            U.Email AS email, 
            U.UserID AS userid, 
            WM.Nickname AS nickname
        FROM Users U
        JOIN ChannelMembership CM ON U.UserID = CM.UserID
        LEFT JOIN WorkspaceMembership WM ON (U.UserID = WM.UserID AND CM.WorkspaceID = WM.WorkspaceID)
        WHERE CM.WorkspaceID = %s 
        AND CM.ChannelName = %s
    """
    return Database.execute_query(query, (workspace_id, channel_name))


def get_user_dm_channels(user_id, workspace_id):
    """Get all DM channels for a user in a workspace"""
    query = """
    SELECT C.WorkspaceID, C.ChannelName, C.ChannelType, C.Description, C.TimestampCreated
    FROM Channel C
    JOIN ChannelMembership CM ON C.WorkspaceID = CM.WorkspaceID AND C.ChannelName = CM.ChannelName
    WHERE C.WorkspaceID = %s 
      AND C.ChannelType = 'direct'
      AND CM.UserID = %s
      AND CM.TimestampJoined IS NOT NULL
    ORDER BY C.TimestampCreated DESC
    """
    return Database.execute_query(query, (workspace_id, user_id))