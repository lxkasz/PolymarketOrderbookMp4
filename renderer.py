from PIL import Image, ImageDraw, ImageFont
from typing import Any

FontType = Any  # Pillow font objects vary by backend

# Config imports
from config import (
    WIDTH, HEIGHT, BG_COLOR, ASK_COLOR, BID_COLOR, TEXT_COLOR,
    SEPARATOR_COLOR, HEADER_BG, PANEL_WIDTH, HEADER_HEIGHT,
    ROW_HEIGHT, PADDING, LEFT_PANEL_X, RIGHT_PANEL_X,
    LADDER_LEVELS, PRICE_FORMAT, SIZE_FORMAT, FONT_PRIMARY, FONT_FALLBACK
)


class LadderState:
    """Simple dataclass-like structure."""
    def __init__(self, bids: list, asks: list):
        self.bids = bids   # list of tuple[float, float] | None, length LADDER_LEVELS
        self.asks = asks   # list of tuple[float, float] | None, length LADDER_LEVELS


class Renderer:
    def __init__(self, team_name: str):
        """
        Try to load FONT_PRIMARY at sizes 24, 32, and 48 using ImageFont.truetype.
        If unavailable, use ImageFont.load_default() for all sizes.
        Store font objects: font_small, font_medium, font_large, font_timestamp.

        Pre-render a base template image containing all static visual elements.
        """
        self.font_small = self._load_font(24)
        self.font_medium = self._load_font(32)
        self.font_large = self._load_font(48)
        self.font_timestamp = self._load_font(28)
        self._team_name = team_name
        
        # Pre-compute center_y for separator lines
        ladder_top = HEADER_HEIGHT
        ladder_height = HEIGHT - ladder_top
        self._center_y = ladder_top + ladder_height // 2
        
        # Pre-compute row y-positions (same formula as before)
        self._ask_y_positions = []
        self._bid_y_positions = []
        for i in range(LADDER_LEVELS):
            ask_y = self._center_y - ROW_HEIGHT * (LADDER_LEVELS - i)
            self._ask_y_positions.append(ask_y)
            bid_y = self._center_y + ROW_HEIGHT * (i + 1)
            self._bid_y_positions.append(bid_y)
        
        # Build the static base template once
        self._base_template = self._build_base_template(team_name)

    def _load_font(self, size: int) -> FontType:
        try:
            return ImageFont.truetype(FONT_PRIMARY, size)
        except Exception:
            return ImageFont.load_default()

    def _build_base_template(self, team_name: str) -> Image.Image:
        """Build the static base template image with all non-dynamic elements."""
        img = Image.new("RGB", (WIDTH, HEIGHT), BG_COLOR)
        draw = ImageDraw.Draw(img)
        
        # Draw left panel header bar
        left_header_rect = (LEFT_PANEL_X, 0, LEFT_PANEL_X + PANEL_WIDTH, HEADER_HEIGHT)
        draw.rectangle(left_header_rect, fill=HEADER_BG)
        
        # Draw right panel header bar
        right_header_rect = (RIGHT_PANEL_X, 0, RIGHT_PANEL_X + PANEL_WIDTH, HEADER_HEIGHT)
        draw.rectangle(right_header_rect, fill=HEADER_BG)
        
        # Draw left panel header text centered (using anchor "mm")
        left_header_text = f"MONEYLINE — {team_name}"
        left_center_x = LEFT_PANEL_X + PANEL_WIDTH // 2
        draw.text((left_center_x, HEADER_HEIGHT // 2), left_header_text, 
                  fill=TEXT_COLOR, font=self.font_medium, anchor="mm")
        
        # Draw right panel header text centered (using anchor "mm")
        right_header_text = f"MAP 1 — {team_name}"
        right_center_x = RIGHT_PANEL_X + PANEL_WIDTH // 2
        draw.text((right_center_x, HEADER_HEIGHT // 2), right_header_text, 
                  fill=TEXT_COLOR, font=self.font_medium, anchor="mm")
        
        # Draw horizontal separator line for left panel
        draw.line([(LEFT_PANEL_X, self._center_y), (LEFT_PANEL_X + PANEL_WIDTH, self._center_y)], 
                  fill=SEPARATOR_COLOR, width=2)
        
        # Draw horizontal separator line for right panel
        draw.line([(RIGHT_PANEL_X, self._center_y), (RIGHT_PANEL_X + PANEL_WIDTH, self._center_y)], 
                  fill=SEPARATOR_COLOR, width=2)
        
        # Draw vertical separator line between panels
        draw.line([(PANEL_WIDTH, 0), (PANEL_WIDTH, HEIGHT)], fill=SEPARATOR_COLOR, width=2)
        
        return img

    def _draw_dynamic_ladder(self, draw: ImageDraw.Draw, panel_x: int, 
                             ladder_state: LadderState | None) -> None:
        """
        Draw only the dynamic text rows (prices and sizes) for a panel.
        Does NOT draw header bar, separator line, or background - those are in the template.
        """
        # Determine data based on panel side
        if panel_x == LEFT_PANEL_X:
            asks = ladder_state.asks if ladder_state else [None] * LADDER_LEVELS
            bids = ladder_state.bids if ladder_state else [None] * LADDER_LEVELS
            price_color = ASK_COLOR
            bid_color = BID_COLOR
        else:
            asks = ladder_state.asks if ladder_state else [None] * LADDER_LEVELS
            bids = ladder_state.bids if ladder_state else [None] * LADDER_LEVELS
            price_color = ASK_COLOR
            bid_color = BID_COLOR
        
        panel_width = PANEL_WIDTH
        
        # Draw asks (descending from top to bottom near separator)
        for i, y_center in enumerate(self._ask_y_positions):
            idx = i  # ask_rows index i corresponds to ladder index i
            if asks[idx] is None:
                price_text = "—"
                size_text = "—"
                color = (100, 100, 100)
            else:
                price, size = asks[idx]
                price_text = PRICE_FORMAT.format(price)
                size_text = SIZE_FORMAT.format(size)
                color = price_color
            
            # Draw price (left-aligned using anchor "lm")
            draw.text((panel_x + PADDING, y_center), price_text, fill=color, 
                      font=self.font_small, anchor="lm")
            
            # Draw size (right-aligned using anchor "rm")
            draw.text((panel_x + panel_width - PADDING, y_center), size_text, fill=color, 
                      font=self.font_small, anchor="rm")
        
        # Draw bids (descending from separator down)
        for i, y_center in enumerate(self._bid_y_positions):
            idx = i  # bid_rows index i corresponds to ladder index i
            if bids[idx] is None:
                price_text = "—"
                size_text = "—"
                color = (100, 100, 100)
            else:
                price, size = bids[idx]
                price_text = PRICE_FORMAT.format(price)
                size_text = SIZE_FORMAT.format(size)
                color = bid_color
            
            # Draw price (left-aligned using anchor "lm")
            draw.text((panel_x + PADDING, y_center), price_text, fill=color, 
                      font=self.font_small, anchor="lm")
            
            # Draw size (right-aligned using anchor "rm")
            draw.text((panel_x + panel_width - PADDING, y_center), size_text, fill=color, 
                      font=self.font_small, anchor="rm")

    def render_frame(self, ml_state: LadderState | None, map1_state: LadderState | None,
                     team_name: str, utc_str: str) -> Image.Image:
        """
        Render a single frame by copying the base template and drawing dynamic elements.
        
        Dynamic elements:
        - UTC timestamp at top-center
        - Ask/bid prices and sizes for both panels
        
        Static elements (from template):
        - Background color
        - Header bars and header text
        - Separator lines
        - Vertical separator
        
        Return the PIL Image object.
        """
        # Start with pre-rendered template
        img = self._base_template.copy()
        draw = ImageDraw.Draw(img)
        
        # Draw UTC timestamp at bottom-center so it never overlaps headers or ladder
        draw.text((WIDTH // 2, HEIGHT - PADDING), utc_str, fill=TEXT_COLOR,
                  font=self.font_timestamp, anchor="mb")
        
        # Draw left panel dynamic ladder text
        self._draw_dynamic_ladder(draw, LEFT_PANEL_X, ml_state)
        
        # Draw right panel dynamic ladder text
        self._draw_dynamic_ladder(draw, RIGHT_PANEL_X, map1_state)
        
        return img
