import ctypes
import tkinter as tk
import yfinance as yf
from win32api import GetMonitorInfo, MonitorFromPoint
from datetime import datetime, time
import webbrowser

ctypes.windll.shcore.SetProcessDpiAwareness(1)

# Configuration
# Default symbols sorted A-Z
AVAILABLE_SYMBOLS = ["AVUV", "NTSX", "NVDA", "QQQ", "SCHB", "SPY", "TLT", "^TNX", "TSLA", "VIX"]
CURRENT_SYMBOL = "TSLA"  # Always start with TSLA
UPDATE_INTERVAL = 60000  # 60 seconds
BG_COLOR = "#252525"
UP_COLOR = "#02bd46"
DOWN_COLOR = "#ff2626"
NEUTRAL_COLOR = "#ffffff"
FLASH_DURATION = 500  # milliseconds
FLASH_THRESHOLD = 1.0  # Flash if price moves >1%

# Session indicator symbols
SESSION_RTH_EMOJI = "🔔"
SESSION_ETH_EMOJI = "🌙"
SESSION_RTH_FALLBACK = "●"
SESSION_ETH_FALLBACK = "○"
SESSION_CLOSED_SYMBOL = "◌"

# Track last price for flashing
last_price = None
is_flashing = False

def get_session_indicator(session_type):
    """Get session indicator symbol and color based on session type.
    Returns tuple of (symbol, color)
    """
    session_lower = session_type.lower()
    
    # RTH - market open (9:30am-4pm ET)
    if session_lower == "regular":
        # Try emoji first, fallback to unicode dot
        try:
            # Test if emoji renders (this is a simple heuristic)
            return (SESSION_RTH_EMOJI, "#d4af37")  # Gold color
        except:
            return (SESSION_RTH_FALLBACK, "#d4af37")  # Gold dot fallback
    
    # Extended hours (pre/post market with fresh data)
    elif "pre" in session_lower or "after" in session_lower or "post" in session_lower:
        # Try emoji first, fallback to hollow circle
        try:
            return (SESSION_ETH_EMOJI, "#ffa500")  # Orange color
        except:
            return (SESSION_ETH_FALLBACK, "#ffa500")  # Hollow circle fallback
    
    # Closed or stale data
    else:
        return (SESSION_CLOSED_SYMBOL, "#666666")  # Gray color

def is_market_hours():
    """Check if it's during market hours (9:30 AM - 4:00 PM ET, Mon-Fri)"""
    now = datetime.now()
    if now.weekday() >= 5:  # Saturday or Sunday
        return False
    market_open = time(9, 30)
    market_close = time(16, 0)
    return market_open <= now.time() <= market_close

def format_price(price):
    """Format price to 2 decimal places with thousands separator"""
    return f"{price:,.2f}"

def format_percent(percent):
    """Format percentage change with + or - sign"""
    sign = "+" if percent >= 0 else ""
    return f"{sign}{percent:.2f}%"

def show_tooltip_handler(event):
    """Show tooltip with current data"""
    if not hasattr(root, 'tooltip_data') or not root.tooltip_data:
        return
    
    # Create tooltip window
    tooltip = tk.Toplevel(root)
    tooltip.wm_overrideredirect(True)
    tooltip.wm_attributes("-topmost", True)
    tooltip.configure(bg="#ffffe0")
    
    # Calculate dimensions based on content
    max_line_length = 0
    for line_item in root.tooltip_data:
        if isinstance(line_item, list):
            # Multi-segment line - sum all segments
            line_len = sum(len(seg[0]) for seg in line_item)
        else:
            # Single segment line
            line_len = len(line_item[0])
        max_line_length = max(max_line_length, line_len)
    
    num_lines = len(root.tooltip_data)
    
    # Create a Text widget instead of Label for color support
    text_widget = tk.Text(
        tooltip,
        background="#ffffe0",
        relief="solid",
        borderwidth=1,
        font=("Segoe UI", 9),
        padx=8,
        pady=6,
        wrap=tk.NONE,
        width=max_line_length,
        height=num_lines,
        cursor="arrow",
        highlightthickness=0
    )
    text_widget.pack()
    
    # Configure color tags
    text_widget.tag_config("green", foreground=UP_COLOR)
    text_widget.tag_config("red", foreground=DOWN_COLOR)
    text_widget.tag_config("default", foreground="#000000")
    
    # Insert text with colors
    # Each item can be either (text, color) or [(text1, color1), (text2, color2), ...]
    for i, line_item in enumerate(root.tooltip_data):
        if i > 0:
            text_widget.insert(tk.END, "\n")
        
        # Check if this is a multi-segment line (list) or single segment (tuple)
        if isinstance(line_item, list):
            # Multi-segment line - each segment can have its own color
            for segment_text, segment_color in line_item:
                if segment_color == UP_COLOR:
                    tag = "green"
                elif segment_color == DOWN_COLOR:
                    tag = "red"
                else:
                    tag = "default"
                text_widget.insert(tk.END, segment_text, tag)
        else:
            # Single segment line
            line_text, line_color = line_item
            if line_color == UP_COLOR:
                tag = "green"
            elif line_color == DOWN_COLOR:
                tag = "red"
            else:
                tag = "default"
            text_widget.insert(tk.END, line_text, tag)
    
    # Make text widget read-only
    text_widget.config(state=tk.DISABLED)
    
    # Update to get actual size
    tooltip.update_idletasks()
    tooltip_width = tooltip.winfo_reqwidth()
    tooltip_height = tooltip.winfo_reqheight()
    
    # Get screen dimensions
    screen_width = tooltip.winfo_screenwidth()
    screen_height = tooltip.winfo_screenheight()
    
    # Position tooltip CENTERED ABOVE the ticker window
    # Get the ticker window position
    ticker_x = root.winfo_x()
    ticker_y = root.winfo_y()
    ticker_width = root.winfo_width()
    
    # Center tooltip above the ticker
    x = ticker_x + (ticker_width // 2) - (tooltip_width // 2)
    y = ticker_y - tooltip_height - 10  # 10px gap above ticker
    
    # Constrain to screen bounds
    # Check left edge
    if x < 10:
        x = 10
    
    # Check right edge
    if x + tooltip_width > screen_width - 10:
        x = screen_width - tooltip_width - 10
    
    # Check top edge - if no room above, show below ticker
    if y < 10:
        y = ticker_y + root.winfo_height() + 10  # Show below ticker
    
    # Check bottom edge
    if y + tooltip_height > screen_height - 10:
        y = screen_height - tooltip_height - 10
    
    tooltip.wm_geometry(f"+{x}+{y}")
    
    # Store tooltip reference on widget
    event.widget.tooltip = tooltip
    
def hide_tooltip_handler(event):
    """Hide tooltip"""
    if hasattr(event.widget, 'tooltip') and event.widget.tooltip:
        event.widget.tooltip.destroy()
        event.widget.tooltip = None

def update_tooltip(text):
    """Update tooltip text for all widgets"""
    # Store tooltip text globally for next hover
    root.tooltip_text = text

def flash_window():
    """Flash the window background briefly"""
    global is_flashing
    if is_flashing:
        return
    
    is_flashing = True
    original_bg = main_frame['bg']
    
    # Flash to white
    main_frame.configure(bg="#ffffff")
    top_frame.configure(bg="#ffffff")
    bottom_frame.configure(bg="#ffffff")
    for widget in [trend_indicator, symbol_label, price_label, percent_label, vwap_label, rs_indicator, session_label, range_label, volume_label]:
        widget.configure(bg="#ffffff")
    
    # Flash back after delay
    def restore_bg():
        global is_flashing
        main_frame.configure(bg=original_bg)
        top_frame.configure(bg=original_bg)
        bottom_frame.configure(bg=original_bg)
        for widget in [trend_indicator, symbol_label, price_label, percent_label, vwap_label, rs_indicator, session_label, range_label, volume_label]:
            widget.configure(bg=original_bg)
        is_flashing = False
    
    root.after(FLASH_DURATION, restore_bg)

def open_chart(event):
    """Open Yahoo Finance chart for the current symbol"""
    global CURRENT_SYMBOL
    url = f"https://finance.yahoo.com/quote/{CURRENT_SYMBOL}"
    webbrowser.open(url)

def cycle_symbol(event):
    """Cycle to the next ticker symbol"""
    global CURRENT_SYMBOL
    current_index = AVAILABLE_SYMBOLS.index(CURRENT_SYMBOL)
    next_index = (current_index + 1) % len(AVAILABLE_SYMBOLS)
    change_symbol(AVAILABLE_SYMBOLS[next_index])

def add_custom_symbol():
    """Prompt user to add a custom symbol"""
    from tkinter import simpledialog
    symbol = simpledialog.askstring("Add Symbol", "Enter ticker symbol (e.g., AAPL, NVDA):")
    if symbol:
        symbol = symbol.upper().strip()
        if symbol and symbol not in AVAILABLE_SYMBOLS:
            AVAILABLE_SYMBOLS.append(symbol)
            # Rebuild the menu
            rebuild_symbol_menu()
            # Switch to the new symbol
            change_symbol(symbol)

def remove_symbol():
    """Remove the current symbol from the list"""
    global CURRENT_SYMBOL
    if len(AVAILABLE_SYMBOLS) <= 1:
        from tkinter import messagebox
        messagebox.showwarning("Cannot Remove", "You must have at least one symbol in the list.")
        return
    
    # Remove current symbol
    AVAILABLE_SYMBOLS.remove(CURRENT_SYMBOL)
    
    # Switch to the first remaining symbol
    change_symbol(AVAILABLE_SYMBOLS[0])
    
    # Rebuild the menu
    rebuild_symbol_menu()

def rebuild_symbol_menu():
    """Rebuild the symbol selection menu"""
    symbol_menu.delete(0, 'end')
    for sym in AVAILABLE_SYMBOLS:
        symbol_menu.add_command(
            label=sym,
            command=lambda s=sym: change_symbol(s)
        )

def change_symbol(symbol):
    """Change the displayed ticker symbol"""
    global CURRENT_SYMBOL, last_price
    CURRENT_SYMBOL = symbol
    last_price = None  # Reset price tracking
    root.title(f"{symbol} Ticker")
    # Display without ^ prefix for cleaner look
    display_symbol = symbol.replace("^", "")
    symbol_label['text'] = display_symbol
    update_price()

def update_price():
    """Fetch and update the stock price"""
    global CURRENT_SYMBOL, last_price
    try:
        # Special handling for indices - VIX needs ^, TNX already has it
        if CURRENT_SYMBOL == "VIX":
            symbol_to_fetch = f"^{CURRENT_SYMBOL}"
        else:
            symbol_to_fetch = CURRENT_SYMBOL  # ^TNX already has the ^
        
        ticker = yf.Ticker(symbol_to_fetch)
        
        # Get the most current price available - try fast_info first (includes extended hours)
        display_price = None
        previous_close = None
        session_type = "Regular"
        
        try:
            fi = ticker.fast_info
            if hasattr(fi, 'lastPrice') and fi.lastPrice:
                display_price = fi.lastPrice
                previous_close = fi.regularMarketPreviousClose if hasattr(fi, 'regularMarketPreviousClose') else None
                
                # Detect session type
                if hasattr(fi, 'marketState'):
                    if fi.marketState == "POST":
                        session_type = "After Hours"
                    elif fi.marketState == "PRE":
                        session_type = "Pre Market"
                    elif fi.marketState == "CLOSED":
                        session_type = "Closed"
                print(f"Got price from fast_info: {display_price} ({session_type})")
        except Exception as e:
            print(f"fast_info failed: {e}")
        
        # Fallback to history with prepost=True - this gets us the last traded price including extended hours
        if display_price is None:
            try:
                # Get last 2 days with 1-min intervals including pre/post market
                hist = ticker.history(period="2d", interval="1m", prepost=True)
                if not hist.empty:
                    latest = hist.iloc[-1]
                    display_price = latest['Close']
                    
                    # Determine session based on time
                    from datetime import time
                    now = datetime.now().time()
                    market_open = time(9, 30)
                    market_close = time(16, 0)
                    after_hours_close = time(20, 0)  # 8 PM ET
                    
                    if now < market_open:
                        session_type = "Pre Market"
                    elif market_open <= now <= market_close:
                        session_type = "Regular"
                    elif market_close < now <= after_hours_close:
                        session_type = "After Hours"
                    else:
                        session_type = "Closed (Last AH)"
                    
                    print(f"Got price from history: {display_price} ({session_type})")
            except Exception as e:
                print(f"history fallback failed: {e}")
        
        # Final fallback to info dict - try postMarketPrice first (holds last AH price)
        # Get info dict once and reuse it
        info = None
        if display_price is None:
            info = ticker.info
            # postMarketPrice should hold the last after-hours price even after 8 PM
            if 'postMarketPrice' in info and info['postMarketPrice']:
                display_price = info['postMarketPrice']
                session_type = "After Hours Close"
            elif 'preMarketPrice' in info and info['preMarketPrice']:
                display_price = info['preMarketPrice']
                session_type = "Pre Market"
            elif 'currentPrice' in info and info['currentPrice']:
                display_price = info['currentPrice']
            else:
                display_price = info.get('regularMarketPrice', 0)
            
            if previous_close is None:
                previous_close = info.get('previousClose', info.get('regularMarketPreviousClose', display_price))
        
        # Get previous close if we don't have it yet
        if previous_close is None:
            if info is None:
                info = ticker.info
            previous_close = info.get('previousClose', info.get('regularMarketPreviousClose', display_price))
        
        # Calculate percentage change
        price_change = display_price - previous_close
        percent_change = (price_change / previous_close) * 100 if previous_close else 0
        
        # Fetch SPY and QQQ changes for market indicator
        spy_change_pct = 0
        qqq_change_pct = 0
        try:
            spy_ticker = yf.Ticker("SPY")
            spy_info = spy_ticker.info
            spy_current = spy_info.get('currentPrice', spy_info.get('regularMarketPrice', 0))
            spy_prev_close = spy_info.get('previousClose', spy_info.get('regularMarketPreviousClose', spy_current))
            if spy_prev_close:
                spy_change_pct = ((spy_current - spy_prev_close) / spy_prev_close) * 100
        except Exception as e:
            print(f"DEBUG: SPY fetch failed: {e}")
        
        try:
            qqq_ticker = yf.Ticker("QQQ")
            qqq_info = qqq_ticker.info
            qqq_current = qqq_info.get('currentPrice', qqq_info.get('regularMarketPrice', 0))
            qqq_prev_close = qqq_info.get('previousClose', qqq_info.get('regularMarketPreviousClose', qqq_current))
            if qqq_prev_close:
                qqq_change_pct = ((qqq_current - qqq_prev_close) / qqq_prev_close) * 100
        except Exception as e:
            print(f"DEBUG: QQQ fetch failed: {e}")
        
        # Calculate relative strength vs SPY (unless we ARE SPY or VIX)
        relative_strength = 0
        if CURRENT_SYMBOL not in ["SPY", "VIX"]:
            relative_strength = percent_change - spy_change_pct
            print(f"DEBUG: Stock: {percent_change:.2f}%, SPY: {spy_change_pct:.2f}%, RS: {relative_strength:.2f}%")
        
        # Check for big move and flash
        if last_price is not None:
            price_move_pct = abs((display_price - last_price) / last_price * 100)
            if price_move_pct >= FLASH_THRESHOLD:
                flash_window()
        last_price = display_price
        
        # Get daily high/low - try history first for VIX and indices
        day_high = None
        day_low = None
        
        # Try getting from history first (more reliable for indices)
        try:
            today_data = ticker.history(period='1d', interval='1m')
            if len(today_data) > 0:
                day_high = float(today_data['High'].max())  # Get highest high of the day
                day_low = float(today_data['Low'].min())    # Get lowest low of the day
                print(f"Got range from history: {day_low} - {day_high}")  # Debug
        except:
            pass
        
        # Fall back to info if history didn't work
        if day_high is None or day_low is None or day_high == day_low:
            day_high = info.get('dayHigh') or info.get('regularMarketDayHigh')
            day_low = info.get('dayLow') or info.get('regularMarketDayLow')
        
        print(f"Range for {CURRENT_SYMBOL}: Low={day_low}, High={day_high}")  # Debug
        
        # Calculate position in range
        if day_high and day_low and day_high > day_low:
            range_position = (display_price - day_low) / (day_high - day_low)
            range_position = max(0, min(1, range_position))  # Clamp to 0-1
            
            print(f"DEBUG: Price={display_price}, Low={day_low}, High={day_high}, Position={range_position:.3f}")  # Debug
            
            # Create compact range with 3-segment bar 
            bar_length = 3
            dot_position = round(range_position * bar_length)  # Use round() instead of int()
            dot_position = min(dot_position, bar_length)  # Ensure we don't exceed bar_length
            
            print(f"DEBUG: dot_position = round({range_position:.3f} * {bar_length}) = {dot_position}")  # Debug
            
            range_bar = "━" * dot_position + "⬤" + "━" * (bar_length - dot_position)  # ⬤ is larger than ●
            # Adaptive padding based on number size (2 digits for VIX, 3 for stocks)
            pad_width = 2 if day_high < 100 else 3
            low_str = str(int(day_low)).rjust(pad_width)
            high_str = str(int(day_high)).ljust(pad_width)
            range_text = f"{low_str} {range_bar} {high_str}"  # Add spaces around bar
            range_label['text'] = range_text
        else:
            # No range data available - use formatted placeholder
            range_label['text'] = "  ━━━  "  # Padded placeholder to maintain spacing
        
        # Get volume data
        hist = ticker.history(period='1y')  # Get 1 year for 200-day SMA
        
        # Reuse info if we already fetched it, otherwise get it now
        if info is None:
            info = ticker.info
        
        # Initialize default values
        current_volume = 0
        avg_volume = 0
        volume_ratio = 0
        ema8 = 0
        ema21 = 0
        sma50 = 0
        sma100 = 0
        sma200 = 0
        vwap = 0
        
        # Calculate VWAP for today
        try:
            today_hist = ticker.history(period='1d', interval='1m')
            if not today_hist.empty and 'Volume' in today_hist.columns:
                # VWAP = sum(price * volume) / sum(volume)
                typical_price = (today_hist['High'] + today_hist['Low'] + today_hist['Close']) / 3
                vwap = (typical_price * today_hist['Volume']).sum() / today_hist['Volume'].sum()
                print(f"DEBUG: VWAP = {vwap:.2f}, current price = {display_price:.2f}")
        except Exception as e:
            print(f"DEBUG: VWAP calculation failed: {e}")
        
        print(f"DEBUG: hist length = {len(hist)}")  # Debug
        
        if len(hist) >= 200:
            current_volume = info.get('volume', info.get('regularMarketVolume', 0))
            avg_volume = hist['Volume'].tail(60).mean()  # 60-day avg volume
            
            print(f"DEBUG: current_volume = {current_volume:,}, avg_volume = {avg_volume:,.0f}")  # Debug
            
            if avg_volume > 0 and current_volume > 0:
                volume_ratio = current_volume / avg_volume
                
                print(f"DEBUG: volume_ratio = {volume_ratio:.2f}")  # Debug
                
                # Create volume bar with 6 blocks - scaled to match color thresholds
                # 0-50% = 1-2 blocks (red/very low)
                # 50-150% = 3-4 blocks (gray/normal) 
                # 150%+ = 5-6 blocks (green/high)
                if volume_ratio < 0.25:
                    filled_blocks = 1  # Very very low
                elif volume_ratio < 0.50:
                    filled_blocks = 2  # Low (red threshold)
                elif volume_ratio < 1.0:
                    filled_blocks = 3  # Below average (gray range)
                elif volume_ratio < 1.5:
                    filled_blocks = 4  # Above average (gray range)
                elif volume_ratio < 2.0:
                    filled_blocks = 5  # High (green range)
                else:
                    filled_blocks = 6  # Very high
                    
                volume_bar = "█" * filled_blocks + "░" * (6 - filled_blocks)
                volume_label['text'] = f"Vol: {volume_bar}"
                
                print(f"DEBUG: filled_blocks = {filled_blocks}, volume_bar = {volume_bar}")  # Debug
                
                # Color volume bars: red (very low), gray (normal), green (above average)
                if volume_ratio > 1.0:  # Above average volume (>100%)
                    volume_label['fg'] = UP_COLOR
                elif volume_ratio < 0.5:  # Very low volume (<50%)
                    volume_label['fg'] = DOWN_COLOR
                else:  # Below average (50-100%)
                    volume_label['fg'] = "#999999"
            else:
                print(f"DEBUG: No valid volume data (avg={avg_volume}, current={current_volume})")  # Debug
                # For indices like VIX, show N/A instead of hollow bars
                if CURRENT_SYMBOL == "VIX":
                    volume_label['text'] = "Vol: N/A"
                else:
                    volume_label['text'] = "Vol: ░░░░░░"
                volume_label['fg'] = "#999999"
            
            # Calculate EMAs for short-term (8/21) and SMAs for long-term
            ema8 = hist['Close'].ewm(span=8, adjust=False).mean().iloc[-1]
            ema21 = hist['Close'].ewm(span=21, adjust=False).mean().iloc[-1]
            sma50 = hist['Close'].rolling(window=50).mean().iloc[-1]
            sma100 = hist['Close'].rolling(window=100).mean().iloc[-1]
            sma200 = hist['Close'].rolling(window=200).mean().iloc[-1]
            
            # Determine trend indicator (green if 8 EMA > 21 EMA, red if below)
            trend_color = UP_COLOR if ema8 > ema21 else DOWN_COLOR
            trend_indicator['fg'] = trend_color
        elif len(hist) >= 20:
            # At least calculate short-term SMAs
            current_volume = info.get('volume', info.get('regularMarketVolume', 0))
            avg_volume = hist['Volume'].mean()
            volume_ratio = current_volume / avg_volume if avg_volume > 0 else 0
            
            if volume_ratio > 0:
                # Create volume bar with 6 blocks - scaled to match color thresholds
                # 0-50% = 1-2 blocks (red/very low)
                # 50-150% = 3-4 blocks (gray/normal) 
                # 150%+ = 5-6 blocks (green/high)
                if volume_ratio < 0.25:
                    filled_blocks = 1  # Very very low
                elif volume_ratio < 0.50:
                    filled_blocks = 2  # Low (red threshold)
                elif volume_ratio < 1.0:
                    filled_blocks = 3  # Below average (gray range)
                elif volume_ratio < 1.5:
                    filled_blocks = 4  # Above average (gray range)
                elif volume_ratio < 2.0:
                    filled_blocks = 5  # High (green range)
                else:
                    filled_blocks = 6  # Very high
                    
                volume_bar = "█" * filled_blocks + "░" * (6 - filled_blocks)
                volume_label['text'] = f"Vol: {volume_bar}"
                
                # Color volume bars: red (very low), gray (normal), green (above average)
                if volume_ratio > 1.0:  # Above average volume (>100%)
                    volume_label['fg'] = UP_COLOR
                elif volume_ratio < 0.5:  # Very low volume (<50%)
                    volume_label['fg'] = DOWN_COLOR
                else:  # Below average (50-100%)
                    volume_label['fg'] = "#999999"
            else:
                # For indices like VIX, show N/A instead of hollow bars
                if CURRENT_SYMBOL == "VIX":
                    volume_label['text'] = "Vol: N/A"
                else:
                    volume_label['text'] = "Vol: ░░░░░░"
                volume_label['fg'] = "#999999"
            
            ema8 = hist['Close'].ewm(span=8, adjust=False).mean().iloc[-1]
            ema21 = hist['Close'].ewm(span=21, adjust=False).mean().iloc[-1]
            if len(hist) >= 50:
                sma50 = hist['Close'].rolling(window=50).mean().iloc[-1]
            if len(hist) >= 100:
                sma100 = hist['Close'].rolling(window=100).mean().iloc[-1]
            
            trend_color = UP_COLOR if ema8 > ema21 else DOWN_COLOR
            trend_indicator['fg'] = trend_color
        
        # Create detailed tooltip with all data
        # Store as list of items, where each item is either:
        # - (text, color) for single-color lines
        # - [(text1, color1), (text2, color2), ...] for multi-color lines
        
        # Price colored based on vs previous close
        price_color = UP_COLOR if display_price >= previous_close else DOWN_COLOR
        
        tooltip_data = [
            (CURRENT_SYMBOL, None),
            [("Price: ", None), (f"${display_price:,.2f}", price_color)],
            [("Change: ", None), (format_percent(percent_change), UP_COLOR if percent_change >= 0 else DOWN_COLOR)],
            ("─────────────", None),
            (f"High: ${day_high:,.2f}", None),
            (f"Low: ${day_low:,.2f}", None),
            (f"Range: ${(day_high - day_low):,.2f}", None),
            ("─────────────", None),
        ]
        
        # Add VWAP with color
        if vwap > 0:
            tooltip_data.append((f"VWAP: ${vwap:,.2f}", None))
            vwap_position = "Above" if display_price > vwap else "Below"
            vwap_color = UP_COLOR if display_price > vwap else DOWN_COLOR
            tooltip_data.append([("Position: ", None), (f"{vwap_position} VWAP", vwap_color)])
        else:
            tooltip_data.append(("VWAP: N/A", None))
        
        tooltip_data.append(("─────────────", None))
        
        # Add relative strength info if available
        if CURRENT_SYMBOL not in ["SPY", "VIX"] and relative_strength != 0:
            rs_color = UP_COLOR if relative_strength > 0 else DOWN_COLOR
            tooltip_data.extend([
                [("Rel. Strength: ", None), (f"{relative_strength:+.2f}%", rs_color)],
                (f"Status: {'Outperforming' if relative_strength > 0 else 'Underperforming'} SPY", None),
                ("─────────────", None),
            ])
        
        # Color volume ratio: green if >1.5x (high), red if <0.5x (low), else default
        if volume_ratio > 1.5:
            ratio_color = UP_COLOR
        elif volume_ratio < 0.5:
            ratio_color = DOWN_COLOR
        else:
            ratio_color = None
        
        tooltip_data.extend([
            (f"Volume: {current_volume:,.0f}", None),
            (f"Avg Vol: {avg_volume:,.0f}", None),
            [("Ratio: ", None), (f"{volume_ratio:.2f}x", ratio_color)],
            ("─────────────", None),
            ("Moving Averages:", None),
        ])
        
        # Add EMAs/SMAs with colors based on price position
        if ema8 > 0:
            ema8_color = UP_COLOR if display_price > ema8 else DOWN_COLOR
            tooltip_data.append([("  8-EMA:   ", None), (f"${ema8:,.2f}", ema8_color)])
        else:
            tooltip_data.append(("  8-EMA:   N/A", None))
            
        if ema21 > 0:
            ema21_color = UP_COLOR if display_price > ema21 else DOWN_COLOR
            tooltip_data.append([("  21-EMA:  ", None), (f"${ema21:,.2f}", ema21_color)])
        else:
            tooltip_data.append(("  21-EMA:  N/A", None))
            
        if sma50 > 0:
            sma50_color = UP_COLOR if display_price > sma50 else DOWN_COLOR
            tooltip_data.append([("  50-SMA:  ", None), (f"${sma50:,.2f}", sma50_color)])
        else:
            tooltip_data.append(("  50-SMA:  N/A", None))
            
        if sma100 > 0:
            sma100_color = UP_COLOR if display_price > sma100 else DOWN_COLOR
            tooltip_data.append([("  100-SMA: ", None), (f"${sma100:,.2f}", sma100_color)])
        else:
            tooltip_data.append(("  100-SMA: N/A", None))
            
        if sma200 > 0:
            sma200_color = UP_COLOR if display_price > sma200 else DOWN_COLOR
            tooltip_data.append([("  200-SMA: ", None), (f"${sma200:,.2f}", sma200_color)])
        else:
            tooltip_data.append(("  200-SMA: N/A", None))
        
        # Add trend with color
        trend_text = "Bullish" if ema8 > ema21 else "Bearish"
        trend_color = UP_COLOR if ema8 > ema21 else DOWN_COLOR
        tooltip_data.extend([
            ("─────────────", None),
            [("Trend: ", None), (trend_text, trend_color)],
            ("─────────────", None),
        ])
        
        # Add session info - display as "Regular Trading" or "Extended Hours"
        session_display = "Regular Trading" if session_type.lower() == "regular" else "Extended Hours"
        tooltip_data.append((f"Session: {session_display}", None))
        
        # Store tooltip data for the handler
        root.tooltip_data = tooltip_data
        # Keep for backwards compat - flatten multi-segment lines
        text_lines = []
        for item in tooltip_data:
            if isinstance(item, list):
                text_lines.append(''.join(seg[0] for seg in item))
            else:
                text_lines.append(item[0])
        root.tooltip_text = "\n".join(text_lines)
        print(f"Tooltip set: {root.tooltip_text[:50]}...")  # Debug output
        
        # Update price label
        price_label['text'] = format_price(display_price)
        
        # Update session indicator
        session_symbol, session_color = get_session_indicator(session_type)
        session_label['text'] = session_symbol
        session_label['fg'] = session_color
        
        # Update dollar change label (instead of percentage)
        if price_change >= 0:
            percent_label['text'] = f"+${price_change:.2f}"
        else:
            percent_label['text'] = f"-${abs(price_change):.2f}"
        
        # Update VWAP indicator
        if vwap > 0:
            if display_price > vwap:
                vwap_label['text'] = "▲V"  # Using larger triangle arrow
                vwap_label['fg'] = UP_COLOR
            else:
                vwap_label['text'] = "▼V"  # Using larger triangle arrow
                vwap_label['fg'] = DOWN_COLOR
        else:
            vwap_label['text'] = ""
        
        # Update market indicator dots (SPY top, QQQ bottom)
        spy_dot['fg'] = UP_COLOR if spy_change_pct >= 0 else DOWN_COLOR
        qqq_dot['fg'] = UP_COLOR if qqq_change_pct >= 0 else DOWN_COLOR
        
        # Update relative strength indicator
        if CURRENT_SYMBOL not in ["SPY", "VIX"] and relative_strength != 0:
            if relative_strength > 0.5:  # Outperforming SPY by >0.5%
                rs_indicator['text'] = "⊕"
                rs_indicator['fg'] = UP_COLOR
            elif relative_strength < -0.5:  # Underperforming SPY by >0.5%
                rs_indicator['text'] = "⊖"
                rs_indicator['fg'] = DOWN_COLOR
            else:  # Moving with SPY (within 0.5%)
                rs_indicator['text'] = "⊜"
                rs_indicator['fg'] = "#999999"
        else:
            rs_indicator['text'] = ""
        
        # Update EMA/SMA labels (8 EMA, 21 EMA, 50 SMA)
        print(f"DEBUG: ema8={ema8:.2f}, ema21={ema21:.2f}, sma50={sma50:.2f}")  # Debug
        if ema8 > 0:
            ema8_label['text'] = f"8: {ema8:.2f}"
            ema8_label['fg'] = UP_COLOR if display_price > ema8 else DOWN_COLOR
        else:
            ema8_label['text'] = ""
            
        if ema21 > 0:
            ema21_label['text'] = f"21: {ema21:.2f}"
            ema21_label['fg'] = UP_COLOR if display_price > ema21 else DOWN_COLOR
        else:
            ema21_label['text'] = ""
            
        if sma50 > 0:
            sma50_label['text'] = f"50: {sma50:.2f}"
            sma50_label['fg'] = UP_COLOR if display_price > sma50 else DOWN_COLOR
        else:
            sma50_label['text'] = ""
        
        # Set colors based on change
        color = UP_COLOR if price_change >= 0 else DOWN_COLOR
        price_label['fg'] = color
        percent_label['fg'] = color
        
    except Exception as e:
        print(f"Error fetching price: {e}")
        price_label['text'] = "Error"
        percent_label['text'] = ""
        vwap_label['text'] = ""
        spy_dot['fg'] = "#999999"
        qqq_dot['fg'] = "#999999"
        rs_indicator['text'] = ""
        ema8_label['text'] = ""
        ema21_label['text'] = ""
        sma50_label['text'] = ""
        range_label['text'] = ""
        volume_label['text'] = ""
        price_label['fg'] = DOWN_COLOR
        trend_indicator['fg'] = NEUTRAL_COLOR
    
    # Update less frequently when market is closed
    interval = UPDATE_INTERVAL if is_market_hours() else UPDATE_INTERVAL * 5
    root.after(interval, update_price)

def move_to_right():
    """Move window to bottom-right corner"""
    root.geometry(f"320x115+{root.winfo_screenwidth() - 320}+{work_area[3] - 110}")

def move_to_left():
    """Move window to bottom-left corner"""
    root.geometry(f"320x115+0+{work_area[3] - 110}")

def show_menu(event):
    """Show right-click context menu"""
    try:
        menu.tk_popup(event.x_root, event.y_root)
    finally:
        menu.grab_release()

# Create main window
root = tk.Tk()
work_area = GetMonitorInfo(MonitorFromPoint((0, 0))).get("Work")
root.tooltip_text = ""

# Position at bottom-right - balanced padding and closer to taskbar
root.geometry(f"320x115+{root.winfo_screenwidth() - 320}+{work_area[3] - 110}")  # Height 115, moved closer
root.title(f"{CURRENT_SYMBOL} Ticker")
root.configure(bg=BG_COLOR)
root.resizable(False, False)
root.overrideredirect(True)
root.attributes("-topmost", True)

# Create main frame
main_frame = tk.Frame(root, bg=BG_COLOR)
main_frame.pack(fill=tk.BOTH, expand=True, padx=6, pady=5)

# Create left column for indicators (trend dot and RS)
indicator_column = tk.Frame(main_frame, bg=BG_COLOR)
indicator_column.pack(side=tk.LEFT, fill=tk.Y)

# Create trend indicator (colored dot) in indicator column
trend_indicator = tk.Label(
    indicator_column,
    text="●",
    font=("Segoe UI", 12),
    fg=NEUTRAL_COLOR,
    bg=BG_COLOR,
    cursor="hand2"
)
trend_indicator.pack(side=tk.TOP, pady=(1, 0))

# Create relative strength indicator below trend dot in same column
rs_indicator = tk.Label(
    indicator_column,
    text="",
    font=("Segoe UI", 9, "bold"),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
rs_indicator.pack(side=tk.TOP, pady=(2, 0))

# Create session indicator below RS indicator in same column
session_label = tk.Label(
    indicator_column,
    text="",
    font=("Segoe UI", 8),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
session_label.pack(side=tk.TOP, pady=(2, 0))

# Create right column for content (two rows)
content_column = tk.Frame(main_frame, bg=BG_COLOR)
content_column.pack(side=tk.LEFT, fill=tk.BOTH, expand=True, padx=(3, 0))

# First line (top row)
top_frame = tk.Frame(content_column, bg=BG_COLOR)
top_frame.pack(side=tk.TOP, fill=tk.X, pady=(1, 2))

# Create symbol label
symbol_label = tk.Label(
    top_frame,
    text=CURRENT_SYMBOL,
    font=("Segoe UI", 9),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
symbol_label.pack(side=tk.LEFT, padx=(0, 4))

# Create price label
price_label = tk.Label(
    top_frame,
    text="Loading...",
    font=("Segoe UI", 12, "bold"),  # Increased from 11 to 12
    fg=NEUTRAL_COLOR,
    bg=BG_COLOR,
    cursor="hand2"
)
price_label.pack(side=tk.LEFT)

# Create dollar change label (formerly percentage)
percent_label = tk.Label(
    top_frame,
    text="",
    font=("Segoe UI", 10, "bold"),  # Increased from 8 to 10 and made bold
    fg=NEUTRAL_COLOR,
    bg=BG_COLOR,
    cursor="hand2"
)
percent_label.pack(side=tk.LEFT, padx=(4, 0))

# Create VWAP indicator label
vwap_label = tk.Label(
    top_frame,
    text="",
    font=("Segoe UI", 9, "bold"),  # Increased from 7 to 9 and made bold
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
vwap_label.pack(side=tk.LEFT, padx=(4, 0))

# Create market indicator frame for SPY/QQQ dots (side by side)
market_frame = tk.Frame(top_frame, bg=BG_COLOR)
market_frame.pack(side=tk.LEFT, padx=(6, 0))

# SPY dot (left)
spy_dot = tk.Label(
    market_frame,
    text="●",
    font=("Segoe UI", 7),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
spy_dot.pack(side=tk.LEFT, padx=(0, 1))

# QQQ dot (right)
qqq_dot = tk.Label(
    market_frame,
    text="●",
    font=("Segoe UI", 7),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
qqq_dot.pack(side=tk.LEFT, padx=(0, 0))

# Second line (middle row) - EMAs and SMA
ema_frame = tk.Frame(content_column, bg=BG_COLOR)
ema_frame.pack(side=tk.TOP, fill=tk.X, pady=(2, 1))

# Create EMA/SMA labels (8 EMA, 21 EMA, 50 SMA)
ema8_label = tk.Label(
    ema_frame,
    text="",
    font=("Segoe UI", 9, "bold"),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
ema8_label.pack(side=tk.LEFT, padx=(0, 6))

ema21_label = tk.Label(
    ema_frame,
    text="",
    font=("Segoe UI", 9, "bold"),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
ema21_label.pack(side=tk.LEFT, padx=(0, 6))

sma50_label = tk.Label(
    ema_frame,
    text="",
    font=("Segoe UI", 9, "bold"),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
sma50_label.pack(side=tk.LEFT, padx=(0, 0))

# Third line (bottom row) - range and volume
bottom_frame = tk.Frame(content_column, bg=BG_COLOR)
bottom_frame.pack(side=tk.TOP, fill=tk.X, pady=(1, 0))

# Create range indicator label
range_label = tk.Label(
    bottom_frame,
    text="",
    font=("Segoe UI", 8),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
range_label.pack(side=tk.LEFT, padx=(0, 6))

# Create volume label
volume_label = tk.Label(
    bottom_frame,
    text="",
    font=("Segoe UI", 8),
    fg="#999999",
    bg=BG_COLOR,
    cursor="hand2"
)
volume_label.pack(side=tk.LEFT, padx=(0, 2))

# Create context menu
menu = tk.Menu(root, tearoff=0)

# Add symbol selection submenu
symbol_menu = tk.Menu(menu, tearoff=0)
for symbol in AVAILABLE_SYMBOLS:
    symbol_menu.add_command(
        label=symbol,
        command=lambda s=symbol: change_symbol(s)
    )
menu.add_cascade(label="Change Symbol", menu=symbol_menu)

menu.add_command(label="Add Symbol...", command=add_custom_symbol)
menu.add_command(label="Remove Current Symbol", command=remove_symbol)
menu.add_command(label="Open Chart", command=lambda: open_chart(None))
menu.add_separator()
menu.add_command(label="Move to Right", command=move_to_right)
menu.add_command(label="Move to Left", command=move_to_left)
menu.add_separator()
menu.add_command(label="Refresh Now", command=update_price)
menu.add_command(label="Quit", command=root.destroy)

# Bind clicks and tooltips
for widget in [trend_indicator, symbol_label, price_label, percent_label, vwap_label, spy_dot, qqq_dot, rs_indicator, session_label, range_label, volume_label, ema8_label, ema21_label, sma50_label]:
    widget.bind("<Button-1>", cycle_symbol)  # Left-click cycles through tickers
    widget.bind("<Button-3>", show_menu)
    widget.bind("<Enter>", show_tooltip_handler)
    widget.bind("<Leave>", hide_tooltip_handler)
    widget.tooltip = None  # Initialize tooltip reference

# Start updating
update_price()
root.mainloop()