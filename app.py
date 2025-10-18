import os 
from flask import Flask, render_template, request, redirect, url_for
from models import db, Snippet, Tag, get_or_create_tags
from pygments import highlight
from pygments.lexers import get_lexer_by_name, guess_lexer
from pygments.formatters import HtmlFormatter
from sqlalchemy import distinct, or_ # Added 'or_' for search logic

# --- DATABASE PATH FIX: Uses absolute path to solve location issues ---
# Get the absolute path to the directory where app.py is located
basedir = os.path.abspath(os.path.dirname(__file__)) 

app = Flask(__name__)

# CONFIGURATION: Forces the database file to be created ONLY in the project root folder 
# and uses the temporary name 'test_data.db' for debugging purposes.
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'test_data.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)
# --- END DATABASE PATH FIX ---

# --- CSS Generation ---
def generate_pygments_css():
    """Generates the Pygments CSS file and saves it to static/."""
    try:
        formatter = HtmlFormatter(style='monokai')
        css_content = formatter.get_style_defs('.highlight')
        
        if not os.path.exists('static'):
            os.makedirs('static')

        with open('static/pygments_style.css', 'w') as f:
            f.write(css_content)
        print("Pygments CSS file generated successfully.")
    except Exception as e:
        print(f"Error generating pygments_style.css: {e}")


# Create tables and generate CSS on startup
with app.app_context():
    db.create_all()
    generate_pygments_css()

# --- Helper Functions for Code Highlighting ---

def get_highlighted_code(code_string, language=None):
    """Highlights code using Pygments."""
    if not code_string:
        return ""
    try:
        if language:
            lexer = get_lexer_by_name(language, stripall=True)
        else:
            lexer = guess_lexer(code_string)
    except Exception:
        lexer = get_lexer_by_name("text", stripall=True)

    formatter = HtmlFormatter(style='monokai', full=False, linenos='table')
    return highlight(code_string, lexer, formatter)

# --- Routes ---

@app.route('/')
@app.route('/index')
def index():
    search_query = request.args.get('search', '').strip()
    tag_filter = request.args.get('tag')
    lang_filter = request.args.get('lang')
    
    query = Snippet.query.order_by(Snippet.created_at.desc())

    # 1. Apply Search Filter (Full-Text Search)
    if search_query:
        search_term = f'%{search_query}%'
        
        # Build the query part for matching title or code
        title_or_code_filter = or_(
            Snippet.title.like(search_term),
            Snippet.code.like(search_term)
        )
        
        # Build the query part for matching tags (requires joining)
        tag_match_filter = Snippet.tags.any(Tag.name.like(search_term))
        
        # Apply the combined filter
        query = query.filter(or_(title_or_code_filter, tag_match_filter))


    # 2. Apply Tag Filter 
    if tag_filter:
        query = query.join(Snippet.tags).filter(Tag.name == tag_filter)

    # 3. Apply Language Filter 
    if lang_filter:
        query = query.filter(Snippet.language == lang_filter)
    
    snippets = query.all()
    
    all_tags = Tag.query.order_by(Tag.name).all()

    unique_languages = [
        lang[0] for lang in db.session.query(distinct(Snippet.language))
        .filter(Snippet.language != None).order_by(Snippet.language).all()
    ]
    
    return render_template(
        'index.html', 
        snippets=snippets, 
        all_tags=all_tags, 
        unique_languages=unique_languages,
        active_tag=tag_filter,
        active_lang=lang_filter,
        search_query=search_query
    )

@app.route('/snippet/<int:snippet_id>')
def snippet_detail(snippet_id):
    snippet = Snippet.query.get_or_404(snippet_id)
    highlighted_code = get_highlighted_code(snippet.code, snippet.language)
    
    return render_template(
        'snippet_detail.html', 
        snippet=snippet, 
        highlighted_code=highlighted_code
    )

@app.route('/create_snippet', methods=['GET', 'POST'])
def create_snippet():
    if request.method == 'POST':
        title = request.form['title']
        code = request.form['code']
        language = request.form['language'].lower() 
        tags_string = request.form['tags']

        new_snippet = Snippet(title=title, code=code, language=language)
        new_snippet.tags = get_or_create_tags(tags_string) 

        try:
            db.session.add(new_snippet)
            db.session.commit()
            return redirect(url_for('snippet_detail', snippet_id=new_snippet.id))
        except Exception as e:
            db.session.rollback()
            return f'There was an issue creating your snippet: {e}'

    return render_template('add_snippet.html')


@app.route('/edit_snippet/<int:snippet_id>', methods=['GET', 'POST'])
def edit_snippet(snippet_id):
    snippet = Snippet.query.get_or_404(snippet_id)
    
    if request.method == 'POST':
        snippet.title = request.form['title']
        snippet.code = request.form['code']
        snippet.language = request.form['language'].lower() 
        tags_string = request.form['tags']
        
        # Update tags
        snippet.tags.clear()
        snippet.tags = get_or_create_tags(tags_string)

        try:
            db.session.commit()
            return redirect(url_for('snippet_detail', snippet_id=snippet.id))
        except Exception as e:
            db.session.rollback()
            return f'There was an issue updating your snippet: {e}'

    # For GET request: prepare the current tags as a comma-separated string
    current_tags = ','.join([tag.name for tag in snippet.tags])

    return render_template(
        'edit_snippet.html', 
        snippet=snippet, 
        current_tags=current_tags
    )

@app.route('/delete_snippet/<int:snippet_id>', methods=['POST'])
def delete_snippet(snippet_id):
    snippet = Snippet.query.get_or_404(snippet_id)
    
    try:
        db.session.delete(snippet)
        db.session.commit()
        return redirect(url_for('index'))
    except Exception as e:
        db.session.rollback()
        return f'There was an issue deleting your snippet: {e}'

if __name__ == '__main__':
    app.run(debug=True)
