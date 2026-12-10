# Preserve only Viola's authored species while the stock campaign calculates levels.
# No party edits, override of a battle result or writes to progression/save.
module BlueKalosViolaAuthoredTeam
  def self.matches?(trainer)
    return false unless @active.equal?(true) && trainer &&
      trainer.respond_to?(:trainer_type) && trainer.trainer_type==:BLUE_KALOS_VIOLA &&
      trainer.respond_to?(:name) && trainer.name=="Viola" && trainer.respond_to?(:party)
    trainer.party.map(&:species)==[:SURSKIT,:VIVILLON]
  rescue StandardError
    false
  end

  def self.owned_event?
    return false unless defined?(BlueKalosOpening) && BlueKalosOpening.regional_state &&
      defined?($game_map) && $game_map && $game_map.map_id==5010 &&
      $game_map.events[211] && $game_map.events[211].name=="KALOS_VIOLA"
    i=pbMapInterpreter
    i && i.running? && i.instance_variable_get(:@event_id)==211
  rescue StandardError
    false
  end

  def self.during_owned_event
    before=@active
    @active=owned_event?
    yield
  ensure
    @active=before
  end

  module LiveSpecies
    def boss?(trainer)
      return true if BlueKalosViolaAuthoredTeam.matches?(trainer)
      super
    end
  end

  module LeaderCallback
    def viola(*args,&block)
      BlueKalosViolaAuthoredTeam.during_owned_event { super(*args,&block) }
    end
  end

  def self.install!
    return false unless defined?(BlueCampaign) && BlueCampaign.respond_to?(:boss?) &&
      defined?(BlueKalosOpeningBattle) && BlueKalosOpeningBattle.respond_to?(:viola)
    campaign=BlueCampaign.singleton_class
    leader=BlueKalosOpeningBattle.singleton_class
    campaign.prepend(LiveSpecies) unless campaign.ancestors.include?(LiveSpecies)
    leader.prepend(LeaderCallback) unless leader.ancestors.include?(LeaderCallback)
    true
  end
end
