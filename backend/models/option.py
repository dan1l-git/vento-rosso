from database import db

class OptionCategory(db.Model):
    __tablename__ = 'option_categories'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(50), nullable=False)
    ui_type = db.Column(db.String(50))

    options = db.relationship('Option', backref='category', lazy=True)

class Option(db.Model):
    __tablename__ = 'options'
    id = db.Column(db.Integer, primary_key=True)
    category_id = db.Column(db.Integer, db.ForeignKey('option_categories.id'), nullable=False)
    name = db.Column(db.String(100), nullable=False)
    base_price = db.Column(db.Numeric(10, 2), nullable=False)
    visual_asset_url = db.Column(db.String(255), nullable=True)
    hex_code = db.Column(db.String(10), nullable=True)
    sort_order = db.Column(db.Integer, default=0)

class TrimOption(db.Model):
    __tablename__ = 'trim_options'
    id = db.Column(db.Integer, primary_key=True)
    trim_id = db.Column(db.Integer, db.ForeignKey('trims.id'), nullable=False)
    option_id = db.Column(db.Integer, db.ForeignKey('options.id'), nullable=False)
    is_default = db.Column(db.Boolean, default=False)
    override_price = db.Column(db.Numeric(10, 2), nullable=True)

    option = db.relationship('Option')