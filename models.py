from datetime import datetime
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Junction Table for Many-to-Many relationship between Snippet and Tag
snippet_tags = db.Table('snippet_tags',
    db.Column('snippet_id', db.Integer, db.ForeignKey('snippet.id'), primary_key=True),
    db.Column('tag_id', db.Integer, db.ForeignKey('tag.id'), primary_key=True)
)

class Snippet(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    code = db.Column(db.Text, nullable=False)
    language = db.Column(db.String(50), nullable=True) 
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    # Relationship to Tag using the junction table
    tags = db.relationship('Tag', secondary=snippet_tags, lazy='subquery', 
                           backref=db.backref('snippets', lazy=True))

    def __repr__(self):
        return f"Snippet('{self.title}', '{self.language}')"

class Tag(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), unique=True, nullable=False)
    
    def __repr__(self):
        return f"Tag('{self.name}')"


def get_or_create_tags(tag_names):
    """
    Checks if tags exist; creates them if they don't, and returns a list of Tag objects.
    """
    if not tag_names:
        return []
    
    # Process the comma-separated string
    tag_list = [name.strip().lower() for name in tag_names.split(',') if name.strip()]
    tag_objects = []
    
    for tag_name in tag_list:
        tag = Tag.query.filter_by(name=tag_name).first()
        if not tag:
            tag = Tag(name=tag_name)
            db.session.add(tag)
        tag_objects.append(tag)
        
    return tag_objects