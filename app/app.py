import os
import uuid
from flask import Flask, Response, jsonify, request
from flask_swagger_ui import get_swaggerui_blueprint
from datetime import datetime, timezone
from sqlalchemy import desc, func, Table, Column, Integer, ForeignKey, String, Boolean, Text, DateTime

from models import Base, engine, SessionLocal, User, Tweet, Like, Follow, Media, init_db


# Bookmark association table
bookmarks_table = Table(
    'bookmarks',
    Base.metadata,
    Column('user_id', Integer, ForeignKey('users.id'), primary_key=True),
    Column('tweet_id', Integer, ForeignKey('tweets.id'), primary_key=True)
)


# Notification model
class Notification(Base):
    __tablename__ = 'notifications'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    type = Column(String(50), nullable=False)
    from_user_id = Column(Integer, ForeignKey('users.id'), nullable=True)
    tweet_id = Column(Integer, ForeignKey('tweets.id'), nullable=True)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))
    is_read = Column(Boolean, default=False)

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'type': self.type,
            'from_user_id': self.from_user_id,
            'tweet_id': self.tweet_id,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'is_read': self.is_read,
        }


def create_notification(session, user_id, notif_type, from_user_id=None, tweet_id=None):
    """Create a notification for a user."""
    notif = Notification(
        user_id=user_id,
        type=notif_type,
        from_user_id=from_user_id,
        tweet_id=tweet_id
    )
    session.add(notif)

app = Flask(__name__)

# Swagger setup
SWAGGER_URL = '/apidocs'
API_URL = '/apidocs/swagger.json'
swagger_ui_blueprint = get_swaggerui_blueprint(
    SWAGGER_URL,
    API_URL,
    config={
        'app_name': "Corporate Twitter API"
    }
)
app.register_blueprint(swagger_ui_blueprint, url_prefix=SWAGGER_URL)

# Swagger spec
swagger_spec = {
    "swagger": "2.0",
    "info": {
        "title": "Corporate Twitter API",
        "description": "API for a corporate microblogging service",
        "version": "1.0.0"
    },
    "paths": {
        "/api/tweets": {
            "get": {
                "summary": "Get feed of tweets",
                "description": "Returns tweets from followed users sorted by popularity",
                "parameters": [
                    {
                        "name": "api-key",
                        "in": "header",
                        "required": True,
                        "type": "string",
                        "description": "User API key for authentication"
                    }
                ],
                "responses": {
                    "200": {
                        "description": "List of tweets",
                        "schema": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "id": {"type": "integer"},
                                    "content": {"type": "string"},
                                    "author": {"type": "object"},
                                    "created_at": {"type": "string"},
                                    "likes": {"type": "array", "items": {"type": "integer"}},
                                    "likes_count": {"type": "integer"},
                                    "media": {"type": "array"}
                                }
                            }
                        }
                    },
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            },
            "post": {
                "summary": "Create a new tweet",
                "description": "Creates a new tweet with optional media attachments",
                "parameters": [
                    {
                        "name": "api-key",
                        "in": "header",
                        "required": True,
                        "type": "string"
                    },
                    {
                        "name": "body",
                        "in": "body",
                        "required": True,
                        "schema": {
                            "type": "object",
                            "properties": {
                                "tweet_data": {"type": "string"},
                                "tweet_media_ids": {"type": "array", "items": {"type": "integer"}}
                            }
                        }
                    }
                ],
                "responses": {
                    "200": {
                        "description": "Tweet created",
                        "schema": {
                            "type": "object",
                            "properties": {
                                "result": {"type": "boolean"},
                                "tweet_id": {"type": "integer"}
                            }
                        }
                    },
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            }
        },
        "/api/tweets/{tweet_id}": {
            "delete": {
                "summary": "Delete a tweet",
                "description": "Deletes a tweet (only by the author)",
                "parameters": [
                    {
                        "name": "tweet_id",
                        "in": "path",
                        "required": True,
                        "type": "integer"
                    },
                    {
                        "name": "api-key",
                        "in": "header",
                        "required": True,
                        "type": "string"
                    }
                ],
                "responses": {
                    "200": {"description": "Tweet deleted"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"},
                    "403": {"description": "Forbidden - not the author"}
                }
            }
        },
        "/api/tweets/{tweet_id}/likes": {
            "post": {
                "summary": "Like a tweet",
                "parameters": [
                    {"name": "tweet_id", "in": "path", "required": True, "type": "integer"},
                    {"name": "api-key", "in": "header", "required": True, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "Tweet liked"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            },
            "delete": {
                "summary": "Unlike a tweet",
                "parameters": [
                    {"name": "tweet_id", "in": "path", "required": True, "type": "integer"},
                    {"name": "api-key", "in": "header", "required": True, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "Tweet unliked"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            }
        },
        "/api/medias": {
            "post": {
                "summary": "Upload media file",
                "description": "Upload an image file for tweets",
                "parameters": [
                    {"name": "api-key", "in": "header", "required": True, "type": "string"},
                    {"name": "file", "in": "formData", "required": True, "type": "file"}
                ],
                "responses": {
                    "200": {
                        "description": "Media uploaded",
                        "schema": {
                            "type": "object",
                            "properties": {
                                "result": {"type": "boolean"},
                                "media_id": {"type": "integer"}
                            }
                        }
                    },
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            }
        },
        "/api/users/me": {
            "get": {
                "summary": "Get current user profile",
                "parameters": [
                    {"name": "api-key", "in": "header", "required": True, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "User profile with followers and following"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            }
        },
        "/api/users/{user_id}": {
            "get": {
                "summary": "Get user profile",
                "parameters": [
                    {"name": "user_id", "in": "path", "required": True, "type": "integer"},
                    {"name": "api-key", "in": "header", "required": False, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "User profile"},
                    "400": {"description": "Error response"}
                }
            }
        },
        "/api/users/{user_id}/follow": {
            "post": {
                "summary": "Follow a user",
                "parameters": [
                    {"name": "user_id", "in": "path", "required": True, "type": "integer"},
                    {"name": "api-key", "in": "header", "required": True, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "User followed"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            },
            "delete": {
                "summary": "Unfollow a user",
                "parameters": [
                    {"name": "user_id", "in": "path", "required": True, "type": "integer"},
                    {"name": "api-key", "in": "header", "required": True, "type": "string"}
                ],
                "responses": {
                    "200": {"description": "User unfollowed"},
                    "400": {"description": "Error response"},
                    "401": {"description": "Unauthorized"}
                }
            }
        }
    }
}


@app.route('/apidocs/swagger.json')
def swagger_json():
    return jsonify(swagger_spec)


def get_current_user():
    """Authenticate user from api-key header."""
    api_key = request.headers.get('api-key')
    if not api_key:
        return None
    session = SessionLocal()
    try:
        user = session.query(User).filter_by(api_key=api_key).first()
        return user
    finally:
        session.close()


def error_response(error_type, error_message):
    """Return a standard error response."""
    return jsonify({
        'result': False,
        'error_type': error_type,
        'error_message': error_message
    }), 400


# 1. GET /api/users/me - Current user profile
@app.route('/api/users/me', methods=['GET'])
def me():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        db_user = session.query(User).filter_by(id=user.id).first()
        followers = session.query(Follow).filter_by(following_id=user.id).all()
        following = session.query(Follow).filter_by(follower_id=user.id).all()

        result = {
            'result': True,
            'user': {
                'id': db_user.id,
                'name': db_user.name,
                'avatar': db_user.avatar,
                'followers': [{'id': f.follower_id, 'name': session.query(User).get(f.follower_id).name} for f in followers],
                'following': [{'id': f.following_id, 'name': session.query(User).get(f.following_id).name} for f in following],
            }
        }
        return jsonify(result)
    finally:
        session.close()


# 2. GET /api/users/<id> - Other user profile
@app.route('/api/users/<int:user_id>', methods=['GET'])
def get_user(user_id):
    session = SessionLocal()
    try:
        user = session.query(User).filter_by(id=user_id).first()
        if not user:
            return error_response('not_found', 'User not found')

        followers = session.query(Follow).filter_by(following_id=user_id).all()
        following = session.query(Follow).filter_by(follower_id=user_id).all()

        result = {
            'result': True,
            'user': {
                'id': user.id,
                'name': user.name,
                'avatar': user.avatar,
                'followers': [{'id': f.follower_id, 'name': session.query(User).get(f.follower_id).name} for f in followers],
                'following': [{'id': f.following_id, 'name': session.query(User).get(f.following_id).name} for f in following],
            }
        }
        return jsonify(result)
    finally:
        session.close()


# 3. POST /api/tweets - Create tweet
@app.route('/api/tweets', methods=['POST'])
def create_tweet():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    data = request.get_json()
    if not data or 'tweet_data' not in data:
        return error_response('validation', 'tweet_data is required')

    tweet_content = data['tweet_data']
    media_ids = data.get('tweet_media_ids', [])

    session = SessionLocal()
    try:
        tweet = Tweet(
            content=tweet_content,
            author_id=user.id
        )
        session.add(tweet)
        session.flush()

        # Attach media if provided
        if media_ids:
            media_objects = session.query(Media).filter(Media.id.in_(media_ids)).all()
            for media in media_objects:
                media.tweet_id = tweet.id
            tweet.media = media_objects

        session.commit()
        return jsonify({
            'result': True,
            'tweet_id': tweet.id
        })
    except Exception as e:
        session.rollback()
        return error_response('database', str(e))
    finally:
        session.close()


# 4. GET /api/tweets - Get feed
@app.route('/api/tweets', methods=['GET'])
def get_tweets():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    # Get followed user IDs
    session = SessionLocal()
    try:
        following = session.query(Follow).filter_by(follower_id=user.id).all()
        followed_ids = [f.following_id for f in following]

        # Also include own tweets
        followed_ids.append(user.id)

        # Support pagination via query params
        offset = request.args.get('offset', 0, type=int)
        limit = request.args.get('limit', 50, type=int)

        query = (
            session.query(Tweet)
            .outerjoin(Like, Tweet.id == Like.tweet_id)
            .filter(Tweet.author_id.in_(followed_ids))
            .group_by(Tweet.id)
            .order_by(
                func.count(Like.id).desc(),
                Tweet.created_at.desc()
            )
        )

        total_count = query.count()
        tweets = query.offset(offset).limit(limit).all()

        result = {
            'tweets': [tweet.to_dict() for tweet in tweets],
            'total': total_count
        }
        return jsonify(result)
    finally:
        session.close()


# 5. DELETE /api/tweets/<id> - Delete tweet
@app.route('/api/tweets/<int:tweet_id>', methods=['DELETE'])
def delete_tweet(tweet_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        tweet = session.query(Tweet).filter_by(id=tweet_id).first()
        if not tweet:
            return error_response('not_found', 'Tweet not found')

        if tweet.author_id != user.id:
            return error_response('forbidden', 'You can only delete your own tweets')

        session.delete(tweet)
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 6. POST /api/tweets/<id>/likes - Like tweet (with notification)
@app.route('/api/tweets/<int:tweet_id>/likes', methods=['POST'])
def like_tweet(tweet_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        tweet = session.query(Tweet).filter_by(id=tweet_id).first()
        if not tweet:
            return error_response('not_found', 'Tweet not found')

        existing = session.query(Like).filter_by(user_id=user.id, tweet_id=tweet_id).first()
        if existing:
            return error_response('already_exists', 'Already liked')

        like = Like(user_id=user.id, tweet_id=tweet_id)
        session.add(like)

        # Create notification for tweet author
        if tweet.author_id != user.id:
            create_notification(session, tweet.author_id, 'like', user.id, tweet_id)

        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 7. DELETE /api/tweets/<id>/likes - Unlike tweet
@app.route('/api/tweets/<int:tweet_id>/likes', methods=['DELETE'])
def unlike_tweet(tweet_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        like = session.query(Like).filter_by(user_id=user.id, tweet_id=tweet_id).first()
        if not like:
            return error_response('not_found', 'Like not found')

        session.delete(like)
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 8. POST /api/users/<id>/follow - Follow user (with notification)
@app.route('/api/users/<int:user_id>/follow', methods=['POST'])
def follow_user(user_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    if user.id == user_id:
        return error_response('validation', 'Cannot follow yourself')

    session = SessionLocal()
    try:
        target = session.query(User).filter_by(id=user_id).first()
        if not target:
            return error_response('not_found', 'User not found')

        existing = session.query(Follow).filter_by(follower_id=user.id, following_id=user_id).first()
        if existing:
            return error_response('already_exists', 'Already following')

        follow = Follow(follower_id=user.id, following_id=user_id)
        session.add(follow)

        # Create notification for followed user
        create_notification(session, user_id, 'follow', user.id)

        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 9. DELETE /api/users/<id>/follow - Unfollow user
@app.route('/api/users/<int:user_id>/follow', methods=['DELETE'])
def unfollow_user(user_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        follow = session.query(Follow).filter_by(follower_id=user.id, following_id=user_id).first()
        if not follow:
            return error_response('not_found', 'Not following this user')

        session.delete(follow)
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 10. POST /api/medias - Upload media
@app.route('/api/medias', methods=['POST'])
def upload_media():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    if 'file' not in request.files:
        return error_response('validation', 'No file provided')

    file = request.files['file']
    if file.filename == '':
        return error_response('validation', 'No file selected')

    # Save file
    media_dir = os.path.join('/app/media', str(user.id))
    os.makedirs(media_dir, exist_ok=True)

    ext = os.path.splitext(file.filename)[1]
    unique_name = f"{uuid.uuid4()}{ext}"
    file_path = os.path.join(media_dir, unique_name)
    file.save(file_path)

    session = SessionLocal()
    try:
        media = Media(
            filename=file.filename,
            path=f"/media/{user.id}/{unique_name}"
        )
        session.add(media)
        session.commit()
        return jsonify({
            'result': True,
            'media_id': media.id
        })
    except Exception as e:
        session.rollback()
        return error_response('database', str(e))
    finally:
        session.close()


# 11. PATCH /api/tweets - Edit tweet
@app.route('/api/tweets', methods=['PATCH'])
def edit_tweet():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    data = request.get_json()
    if not data or 'id' not in data:
        return error_response('validation', 'Tweet id is required')

    tweet_id = data['id']
    new_content = data.get('content', '')

    session = SessionLocal()
    try:
        tweet = session.query(Tweet).filter_by(id=tweet_id).first()
        if not tweet:
            return error_response('not_found', 'Tweet not found')

        if tweet.author_id != user.id:
            return error_response('forbidden', 'You can only edit your own tweets')

        tweet.content = new_content
        session.commit()
        return jsonify({'result': True})
    except Exception as e:
        session.rollback()
        return error_response('database', str(e))
    finally:
        session.close()


# 12. PUT /api/me - Edit profile
@app.route('/api/me', methods=['PUT'])
def edit_profile():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    data = request.get_json()
    if not data:
        return error_response('validation', 'No data provided')

    session = SessionLocal()
    try:
        db_user = session.query(User).filter_by(id=user.id).first()
        if 'name' in data:
            db_user.name = data['name']
        if 'description' in data:
            db_user.description = data['description']
        if 'website' in data:
            db_user.website = data['website']
        session.commit()
        return jsonify({'result': True})
    except Exception as e:
        session.rollback()
        return error_response('database', str(e))
    finally:
        session.close()


# 13. GET /api/explore - Explore trending/popular tweets
@app.route('/api/explore', methods=['GET'])
def explore():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        # Support pagination via query params
        offset = request.args.get('offset', 0, type=int)
        limit = request.args.get('limit', 50, type=int)

        # Get all tweets from the entire platform, sorted by popularity
        query = (
            session.query(Tweet)
            .outerjoin(Like, Tweet.id == Like.tweet_id)
            .group_by(Tweet.id)
            .order_by(
                func.count(Like.id).desc(),
                Tweet.created_at.desc()
            )
        )

        total_count = query.count()
        tweets = query.offset(offset).limit(limit).all()

        result = {
            'tweets': [tweet.to_dict() for tweet in tweets],
            'total': total_count
        }
        return jsonify(result)
    finally:
        session.close()


# 14a. GET /api/bookmarks - Get user's bookmarked tweets
@app.route('/api/bookmarks', methods=['GET'])
def get_bookmarks():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        # Support pagination
        offset = request.args.get('offset', 0, type=int)
        limit = request.args.get('limit', 50, type=int)

        # Get bookmarked tweet IDs
        bookmarked = session.query(bookmarks_table.c.tweet_id).filter_by(user_id=user.id).all()
        bookmarked_ids = [b[0] for b in bookmarked]

        if not bookmarked_ids:
            return jsonify({'tweets': [], 'total': 0})

        query = (
            session.query(Tweet)
            .outerjoin(Like, Tweet.id == Like.tweet_id)
            .filter(Tweet.id.in_(bookmarked_ids))
            .group_by(Tweet.id)
            .order_by(Tweet.created_at.desc())
        )

        total_count = query.count()
        tweets = query.offset(offset).limit(limit).all()

        result = {
            'tweets': [tweet.to_dict() for tweet in tweets],
            'total': total_count
        }
        return jsonify(result)
    finally:
        session.close()


# 14b. POST /api/tweets/<id>/bookmark - Bookmark a tweet
@app.route('/api/tweets/<int:tweet_id>/bookmark', methods=['POST'])
def bookmark_tweet(tweet_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        tweet = session.query(Tweet).filter_by(id=tweet_id).first()
        if not tweet:
            return error_response('not_found', 'Tweet not found')

        # Check if already bookmarked
        existing = session.query(bookmarks_table).filter_by(user_id=user.id, tweet_id=tweet_id).first()
        if existing:
            return error_response('already_exists', 'Already bookmarked')

        session.execute(bookmarks_table.insert().values(user_id=user.id, tweet_id=tweet_id))
        session.commit()
        return jsonify({'result': True})
    except Exception as e:
        session.rollback()
        return error_response('database', str(e))
    finally:
        session.close()


# 14c. DELETE /api/tweets/<id>/bookmark - Remove bookmark
@app.route('/api/tweets/<int:tweet_id>/bookmark', methods=['DELETE'])
def remove_bookmark(tweet_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        bookmark = session.query(bookmarks_table).filter_by(user_id=user.id, tweet_id=tweet_id).first()
        if not bookmark:
            return error_response('not_found', 'Bookmark not found')

        session.execute(bookmarks_table.delete().where(
            (bookmarks_table.c.user_id == user.id) & (bookmarks_table.c.tweet_id == tweet_id)
        ))
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 15a. GET /api/notifications - Get user's notifications
@app.route('/api/notifications', methods=['GET'])
def get_notifications():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        offset = request.args.get('offset', 0, type=int)
        limit = request.args.get('limit', 50, type=int)

        query = (
            session.query(Notification)
            .filter_by(user_id=user.id)
            .order_by(Notification.created_at.desc())
        )

        total_count = query.count()
        notifications = query.offset(offset).limit(limit).all()

        result = {
            'notifications': [n.to_dict() for n in notifications],
            'total': total_count
        }
        return jsonify(result)
    finally:
        session.close()


# 15b. POST /api/notifications/<id>/read - Mark notification as read
@app.route('/api/notifications/<int:notification_id>/read', methods=['POST'])
def mark_notification_read(notification_id):
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        notification = session.query(Notification).filter_by(id=notification_id, user_id=user.id).first()
        if not notification:
            return error_response('not_found', 'Notification not found')

        notification.is_read = True
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


# 15c. POST /api/notifications/read-all - Mark all as read
@app.route('/api/notifications/read-all', methods=['POST'])
def mark_all_notifications_read():
    user = get_current_user()
    if not user:
        return error_response('auth', 'Invalid API key')

    session = SessionLocal()
    try:
        session.query(Notification).filter_by(user_id=user.id, is_read=False).update({'is_read': True})
        session.commit()
        return jsonify({'result': True})
    finally:
        session.close()


if __name__ == '__main__':
    # Wait for database to be ready
    import time
    max_retries = 30
    for i in range(max_retries):
        try:
            init_db()
            print("Database initialized successfully")
            break
        except Exception as e:
            print(f"Waiting for database... ({i+1}/{max_retries}): {e}")
            time.sleep(2)
    else:
        print("Could not connect to database")

    app.run(host='0.0.0.0', port=5000, debug=True)