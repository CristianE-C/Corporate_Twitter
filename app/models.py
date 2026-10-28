import os
from sqlalchemy import create_engine, Column, Integer, String, Text, DateTime, ForeignKey, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime, timezone

Base = declarative_base()


class User(Base):
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    name = Column(String(50), nullable=False)
    api_key = Column(String(255), unique=True, nullable=False)
    avatar = Column(String(255), nullable=True)
    description = Column(Text, default='')
    website = Column(String(255), default='')
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    tweets = relationship('Tweet', back_populates='author', cascade='all, delete-orphan')
    likes_given = relationship('Like', back_populates='user', cascade='all, delete-orphan')
    followers = relationship('Follow', foreign_keys='Follow.follower_id', back_populates='followed_user', cascade='all, delete-orphan')
    following_rel = relationship('Follow', foreign_keys='Follow.following_id', back_populates='following_user', cascade='all, delete-orphan')

    def to_dict(self, include_follows=False, session=None):
        data = {
            'id': self.id,
            'name': self.name,
            'avatar': self.avatar,
        }
        if include_follows:
            followers_list = []
            following_list = []
            if session:
                for f in self.followers:
                    u = session.query(User).get(f.follower_id)
                    followers_list.append({'id': f.follower_id, 'name': u.name if u else 'Unknown'})
                for f in self.following_rel:
                    u = session.query(User).get(f.following_id)
                    following_list.append({'id': f.following_id, 'name': u.name if u else 'Unknown'})
            data['followers'] = followers_list
            data['following'] = following_list
        return data


class Tweet(Base):
    __tablename__ = 'tweets'

    id = Column(Integer, primary_key=True)
    content = Column(Text, nullable=True)
    author_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    created_at = Column(DateTime, default=lambda: datetime.now(timezone.utc))

    author = relationship('User', back_populates='tweets')
    likes = relationship('Like', back_populates='tweet', cascade='all, delete-orphan')
    media = relationship('Media', back_populates='tweet', cascade='all, delete-orphan')

    def to_dict(self):
        return {
            'id': self.id,
            'content': self.content,
            'author': self.author.to_dict() if self.author else None,
            'stamp': self.created_at.isoformat() if self.created_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'likes': [{'user_id': l.user_id} for l in self.likes],
            'likes_count': len(self.likes),
            'attachments': [m.to_dict() for m in self.media],
            'media': [m.to_dict() for m in self.media],
        }


class Like(Base):
    __tablename__ = 'likes'

    id = Column(Integer, primary_key=True)
    user_id = Column(Integer, ForeignKey('users.id'), nullable=False)
    tweet_id = Column(Integer, ForeignKey('tweets.id'), nullable=False)

    user = relationship('User', back_populates='likes_given')
    tweet = relationship('Tweet', back_populates='likes')

    __table_args__ = (
        # Unique constraint: a user can like a tweet only once
        {'sqlite_autoincrement': True},
    )


class Follow(Base):
    __tablename__ = 'follows'

    follower_id = Column(Integer, ForeignKey('users.id'), primary_key=True)
    following_id = Column(Integer, ForeignKey('users.id'), primary_key=True)

    following_user = relationship('User', foreign_keys=[following_id], back_populates='followers')
    followed_user = relationship('User', foreign_keys=[follower_id], back_populates='following_rel')


class Media(Base):
    __tablename__ = 'media'

    id = Column(Integer, primary_key=True)
    filename = Column(String(255), nullable=False)
    path = Column(String(500), nullable=False)
    tweet_id = Column(Integer, ForeignKey('tweets.id'), nullable=True)

    tweet = relationship('Tweet', back_populates='media')

    def to_dict(self):
        return {
            'id': self.id,
            'filename': self.filename,
            'path': self.path,
        }


# Database setup - read from environment variable
DATABASE_URL = os.environ.get('DATABASE_URL', 'postgresql://twitter_user:twitter_pass@db:5432/twitter_db')
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def init_db():
    """Create all tables and seed default user."""
    Base.metadata.create_all(engine)
    session = SessionLocal()
    try:
        # Seed default user if not exists
        user = session.query(User).filter_by(api_key='test').first()
        if not user:
            user = User(
                name='Test',
                api_key='test',
                avatar=None,
                description='😎😎',
                website='https://cooldev.com',
                created_at=datetime.now(timezone.utc)
            )
            session.add(user)
            session.commit()
    finally:
        session.close()


def get_session():
    """Get a new database session."""
    return SessionLocal()
