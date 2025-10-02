import functions_framework
import requests
from textblob import TextBlob
import os

# These keys will be securely read from the environment variables you set up in Google Cloud
ALPHA_VANTAGE_KEY = os.environ.get('ALPHA_VANTAGE_KEY', 'DEFAULT_KEY')
NEWS_API_KEY = os.environ.get('NEWS_API_KEY', 'DEFAULT_KEY')

def get_stock_data(ticker: str) -> dict:
    """
    Gets real-time stock data from Alpha Vantage.
    """
    print(f"Fetching stock data for {ticker}...")
    url = f'https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={ticker}&apikey={ALPHA_VANTAGE_KEY}'

    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json().get('Global Quote', {})

        if not data:
            return {"error": "No data found for this ticker. It may be invalid or the API limit was reached."}

        formatted_data = {
            "symbol": data.get('01. symbol'),
            "price": data.get('05. price'),
            "high": data.get('03. high'),
            "low": data.get('04. low'),
            "volume": data.get('06. volume')
        }
        return formatted_data
    except requests.exceptions.RequestException as e:
        return {"error": f"API request failed: {e}"}


def get_news_and_sentiment(company_name: str) -> dict:
    """
    Gets news and performs sentiment analysis using NewsAPI and TextBlob.
    """
    print(f"Fetching news for {company_name}...")
    url = f'https://newsapi.org/v2/everything?q={company_name}&language=en&pageSize=3&apiKey={NEWS_API_KEY}'

    try:
        r = requests.get(url)
        r.raise_for_status()
        data = r.json()

        articles = []
        for article in data.get('articles', []):
            analysis = TextBlob(article['title'])
            if analysis.sentiment.polarity > 0.1:
                sentiment = "Positive"
            elif analysis.sentiment.polarity < -0.1:
                sentiment = "Negative"
            else:
                sentiment = "Neutral"

            articles.append({
                "headline": article['title'],
                "source": article['source']['name'],
                "sentiment": sentiment
            })
        return {"articles": articles}
    except requests.exceptions.RequestException as e:
        return {"error": f"API request failed: {e}"}

@functions_framework.http
def gemini_tool_handler(request):
    """
    The main entry point that handles requests from Gemini's function calling feature.
    """
    request_json = request.get_json(silent=True)

    function_call = request_json['calls'][0]
    function_name = function_call['function']
    args = function_call.get('args', {})

    print(f"Received request to call function: {function_name} with args: {args}")

    result = {}
    if function_name == 'get_stock_data':
        result = get_stock_data(ticker=args['ticker'])
    elif function_name == 'get_news_and_sentiment':
        result = get_news_and_sentiment(company_name=args.get('company_name', ''))
    else:
        result = {"error": f"Unknown function: {function_name}"}

    response = {
        "replies": [
            {
                "functionCall": function_name,
                "functionResponse": {
                    "name": function_name,
                    "response": {"result": result}
                }
            }
        ]
    }

    return response