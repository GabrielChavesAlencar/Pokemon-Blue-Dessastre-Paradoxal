# Bridge the two no-prize bedroom battles to the existing campaign payout hook.
# Scope is the objects built by these exact handlers in the Unova QA overlay.
module BlueUnovaBedroomPrize
  module ZeroMoney
    def base_money
      0
    end
  end

  module BuildWithoutPrize
    def build_foe(species)
      foe=super
      accepted=[["Bianca",:UNOVAIAN_B1W1_BIANCA],["Cheren",:UNOVAIAN_B1W1_CHEREN]]
      raise "unexpected Unova bedroom trainer" unless accepted.include?([foe.name,foe.trainer_type])
      foe.extend(ZeroMoney)
      foe
    end
  end

  def self.install
    [BlueUnovaFirstBianca,BlueUnovaFirstCheren].each do |handler|
      sc=handler.singleton_class
      sc.prepend(BuildWithoutPrize) unless sc.ancestors.include?(BuildWithoutPrize)
    end
  end
end
