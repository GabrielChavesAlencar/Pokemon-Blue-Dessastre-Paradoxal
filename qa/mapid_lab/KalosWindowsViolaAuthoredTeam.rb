# Preserve the species of this exact compiled Viola trainer; no other ID is
# treated as a boss. The independent native seal authenticates her PBS and
# the gym before this isolated QA wrapper is enabled. Levels and outcomes
# are left to the stock Campaign::Teams code.
module BlueKalosViolaAuthoredTeam
  def self.matches?(trainer)
    !!(trainer && trainer.respond_to?(:trainer_type) &&
       trainer.trainer_type==:BLUE_KALOS_VIOLA &&
       trainer.respond_to?(:name) && trainer.name=="Viola" &&
       trainer.respond_to?(:version) && (trainer.version || 0)==0)
  end

  module LiveSpecies
    def boss?(trainer)
      return true if BlueStory.current_region=="KALOS" && BlueKalosViolaAuthoredTeam.matches?(trainer)
      super
    end
  end

  module FirstRegionalBattle
    def regional_first_boss?(trainers)
      roster=Array(trainers)
      if current_region=="KALOS" && !regional_full_power? && roster.length==1 &&
         BlueKalosViolaAuthoredTeam.matches?(roster.first)
        return true
      end
      super
    end
  end

  def self.install!
    return false unless defined?(BlueCampaign) && BlueCampaign.respond_to?(:boss?) &&
      defined?(BlueStory) && [:regional_first_boss?,:regional_full_power?,:current_region].all? { |m| BlueStory.respond_to?(m) } &&
      defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.respond_to?(:viola)
    campaign=BlueCampaign.singleton_class
    campaign.prepend(LiveSpecies) unless campaign.ancestors.include?(LiveSpecies)
    story=BlueStory.singleton_class
    story.prepend(FirstRegionalBattle) unless story.ancestors.include?(FirstRegionalBattle)
    true
  end
end
