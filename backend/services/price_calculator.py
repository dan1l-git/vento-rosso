from models import Car, Option, Trim, TrimOption


class PriceCalculator:
    @staticmethod
    def calculate_price(car_id, trim_id, selected_option_ids):
        """
        Dynamically calculates the total vehicle price based on database records.
        Ensures protection against client-side price manipulation.

        Returns: dict with cost breakdown or None if entities are not found.
        """
        # Retrieve main entities from DB
        car = Car.query.get(car_id)
        trim = Trim.query.get(trim_id)

        # Validation: check if car and trim exist and belong to each other
        if not car or not trim or trim.car_id != car.id:
            return None

        base_price = float(car.base_price)
        trim_cost = float(trim.additional_cost)
        options_total = 0.0
        options_breakdown = []

        # Convert ID list to a set to optimize search to O(1)
        selected_set = set(selected_option_ids)

        if selected_set:
            # Retrieve only the options selected by the user from the DB
            options = Option.query.filter(Option.id.in_(selected_set)).all()

            for opt in options:
                # Check for a specific price override for this trim (M:N)
                trim_link = TrimOption.query.filter_by(trim_id=trim.id, option_id=opt.id).first()

                # If there's an override_price in the link table — it takes priority
                if trim_link and trim_link.override_price is not None:
                    final_price = float(trim_link.override_price)
                    is_overridden = True
                else:
                    final_price = float(opt.base_price)
                    is_overridden = False

                options_total += final_price
                options_breakdown.append({
                    "id": opt.id,
                    "name": opt.name,
                    "price": final_price,
                    "is_overridden": is_overridden
                })

        # Final assembly of the total price
        total_price = base_price + trim_cost + options_total

        return {
            "car_id": car.id,
            "trim_id": trim.id,
            "base_price": base_price,
            "trim_cost": trim_cost,
            "options_total": options_total,
            "options_breakdown": options_breakdown,
            "total_price": total_price
        }