# Preserve the species of this exact compiled Viola trainer; no other ID is
# treated as a boss. The independent native seal authenticates her PBS and
# the gym before this isolated QA wrapper is enabled. Levels and outcomes
# are left to the stock Campaign::Teams code.
module BlueKalosViolaAuthoredTeam
  def self.matches?(trainer)
    !!(trainer && trainer.respond_to?(:trainer_type) &&
       trainer.trainer_type==:BLUE_KALOS_VIOLA &&
       trainer.respond_to?(:name) && trainer.name=="Viola")
  end

  module LiveSpecies
    def boss?(trainer)
      return true if BlueKalosViolaAuthoredTeam.matches?(trainer)
      super
    end
  end

  def self.install!
    return false unless defined?(BlueCampaign) && BlueCampaign.respond_to?(:boss?) &&
      defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.respond_to?(:viola)
    campaign=BlueCampaign.singleton_class
    campaign.prepend(LiveSpecies) unless campaign.ancestors.include?(LiveSpecies)
    true
  end
end
