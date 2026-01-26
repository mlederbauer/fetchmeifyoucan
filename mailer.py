"""Email digest sender using smtplib."""

import smtplib
import html
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from typing import List, Dict
from datetime import datetime


def create_html_digest(articles: List[Dict[str, str]]) -> str:
    """
    Create HTML email content from filtered articles.
    
    Args:
        articles: List of article dictionaries with title, summary, link, and source
        
    Returns:
        HTML string for email body
    """
    if not articles:
        return "<html><body><h2>No relevant articles found today.</h2></body></html>"
    
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    article_count = len(articles)
    
    html_content = f"""
    <html>
    <head>
        <style>
            body {{ font-family: Arial, sans-serif; line-height: 1.6; color: #333; }}
            h1 {{ color: #2c3e50; }}
            .article {{ margin-bottom: 30px; padding: 15px; border-left: 4px solid #3498db; background-color: #f8f9fa; }}
            .article h2 {{ margin-top: 0; color: #2980b9; }}
            .article .source {{ color: #7f8c8d; font-size: 0.9em; }}
            .article .summary {{ margin: 10px 0; }}
            .article a {{ color: #3498db; text-decoration: none; }}
            .article a:hover {{ text-decoration: underline; }}
        </style>
    </head>
    <body>
        <h1>Your Weekly RSS Digest</h1>
        <p>Generated on {timestamp}</p>
        <p><strong>{article_count}</strong> relevant articles found:</p>
    """
    
    for article in articles:
        # Escape HTML to prevent injection attacks
        title = html.escape(article['title'])
        source = html.escape(article['source'])
        summary = html.escape(article['summary'])
        link = html.escape(article['link'])
        
        html_content += f"""
        <div class="article">
            <h2>{title}</h2>
            <p class="source">Source: {source}</p>
            <p class="summary">{summary}</p>
            <p><a href="{link}">Read more →</a></p>
        </div>
        """
    
    html_content += """
    </body>
    </html>
    """
    
    return html_content


def send_email_digest(
    smtp_server: str,
    smtp_port: int,
    username: str,
    password: str,
    from_email: str,
    to_email: str,
    articles: List[Dict[str, str]]
) -> bool:
    """
    Send HTML email digest with filtered articles.
    
    Args:
        smtp_server: SMTP server address
        smtp_port: SMTP server port
        username: SMTP username
        password: SMTP password
        from_email: Sender email address
        to_email: Recipient email address
        articles: List of relevant articles
        
    Returns:
        True if email sent successfully, False otherwise
    """
    try:
        # Create message
        msg = MIMEMultipart('alternative')
        msg['Subject'] = f'Weekly RSS Digest - {len(articles)} Relevant Articles - {datetime.now().strftime("%Y-%m-%d")}'
        msg['From'] = from_email
        msg['To'] = to_email
        
        # Create HTML content
        html_content = create_html_digest(articles)
        html_part = MIMEText(html_content, 'html')
        msg.attach(html_part)
        
        # Send email
        print(f"Connecting to SMTP server {smtp_server}:{smtp_port}...")
        server = smtplib.SMTP(smtp_server, smtp_port)
        server.starttls()
        server.login(username, password)
        server.send_message(msg)
        server.quit()
        
        print(f"Email digest sent successfully to {to_email}")
        return True
        
    except Exception as e:
        print(f"Error sending email: {str(e)}")
        return False
