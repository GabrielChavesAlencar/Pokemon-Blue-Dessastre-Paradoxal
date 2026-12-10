# Unit-level negative classifier fixture; native compilation and play are separate.
require "digest"
load ARGV.fetch(0)
Pokemon=Struct.new(:species,:level) do
  def calc_stats; end
  def heal; end
end
Trainer=Struct.new(:trainer_type,:name,:party,:version)
def need(value,name)
  raise name unless value
end
module BlueCampaign
  def self.boss?(trainer) = trainer && trainer.trainer_type==:OTHER_BOSS
  def self.active? = true
  def self.trainer_level(_trainer) = 3
  def self.expand_master_teams(trainers,_level) = trainers
end
module BlueBattleOptions
  def self.snapshot(_mode) = {}
end
module BlueEvolutionScaling
  # The synthetic negative trainer has no authorized above-cap evolution.
  def self.legitimate_trainer_form?(_mon) = false
  def self.upgrade_trainer!(mon)
    mon.species=:NORMALIZED_TEST_SPECIES
  end
end
campaign=File.binread(ARGV.fetch(1)).gsub("\r\n","\n")
need(Digest::SHA1.hexdigest("blob #{campaign.bytesize}\0".b+campaign)=="fcbd2781871a2c4db8625e6c7fb52bd176b47c4b",
     "Unexpected installed campaign source identity")
fragment=campaign[/^  module Teams\n.*?(?=^  module Preparation\n)/m]
need(fragment && fragment.include?("BlueEvolutionScaling.upgrade_trainer!(pkmn)") &&
     fragment.include?("!BlueCampaign.boss?(trainer)"),"Expected existing species normalization call site")
BlueCampaign.module_eval(fragment.force_encoding("UTF-8"),ARGV.fetch(1))
module BlueStory
  def self.enabled? = true
  def self.context = nil
  def self.stage = 0
  def self.adjust(mon,_limit)
    copy=Marshal.load(Marshal.dump(mon))
    copy.species=:SPEWPA if mon.species==:VIVILLON
    copy
  end
end
story=File.binread(ARGV.fetch(2)).gsub("\r\n","\n")
need(Digest::SHA1.hexdigest("blob #{story.bytesize}\0".b+story)=="ee86ce2304880d1fe3125741ee63f2c3b341189b",
     "Unexpected installed Story source identity")
story_gate=story[/^  REGIONAL_BOSS_TYPE = .*?(?=^  def self.bst\(data\);)/m]
story_teams=story[/^  module Teams\n.*?(?=^  module Forms\n)/m]
need(story_gate && story_teams && story_teams.include?("BlueStory.adjust(p,@blue_story_cap)"),
     "Expected live second normalizer")
BlueStory.module_eval(story_gate.force_encoding("UTF-8"),ARGV.fetch(2))
BlueStory.module_eval(story_teams.force_encoding("UTF-8"),ARGV.fetch(2))
class ExistingInitializer
  def initialize(*args)
    @effective_party=args.fetch(2)
  end
  attr_reader :effective_party
  def trainerBattle? = false
  prepend BlueStory::Teams
  prepend BlueCampaign::Teams
end
def effective(trainer)
  args=[nil,nil,[],nil,[trainer]]
  ExistingInitializer.new(*args).effective_party.map { |pkmn| [pkmn.species,pkmn.level] }
end
module BlueKalosOpeningBattle
  def self.viola = false
end
Global=Struct.new(:blue_regions)
$PokemonGlobal=Global.new({"current"=>"KALOS"})
roster=[Pokemon.new(:SURSKIT,10),Pokemon.new(:VIVILLON,12)]
viola=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",roster,0)
bad_name=Trainer.new(:BLUE_KALOS_VIOLA,"Not Viola",roster,0)
bad_type=Trainer.new(:REGIONAL_STANDARD,"Viola",roster,0)
near_type=Trainer.new("BLUE_KALOS_VIOLA","Viola",roster,0)
other_boss=Trainer.new(:OTHER_BOSS,"Unrelated",roster,0)
implicit_v0=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",roster,nil)
bad_ver=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",roster,1)
ordinary_leader=Trainer.new(:BLUE_KALOS_LEADER_TEST,"Another leader",roster,0)
starting_party=Marshal.dump(roster)
need(BlueKalosViolaAuthoredTeam.install!,"Fixture hook didn't install")
need(BlueCampaign.boss?(viola),"Exact Viola was not recognized")
need(!BlueCampaign.boss?(bad_name),"Wrong trainer name")
need(!BlueCampaign.boss?(bad_type) && !BlueCampaign.boss?(near_type),"Wrong trainer type")
need(BlueCampaign.boss?(other_boss),"Existing boss behavior changed")
need(effective(viola)==[[:SURSKIT,3],[:VIVILLON,3]],"The stock normalization path did not preserve Viola species and computed levels")
need(effective(bad_name)==[[:NORMALIZED_TEST_SPECIES,3],[:NORMALIZED_TEST_SPECIES,3]] &&
     effective(bad_type)==[[:NORMALIZED_TEST_SPECIES,3],[:NORMALIZED_TEST_SPECIES,3]],
     "Wrong trainer affected actual normalization path")
need(BlueStory.regional_first_boss?([viola]) &&
     !BlueStory.regional_first_boss?([bad_name]) &&
     !BlueStory.regional_first_boss?([bad_type]) &&
     !BlueStory.regional_first_boss?([bad_ver]) && BlueStory.regional_first_boss?([implicit_v0]) &&
     !BlueStory.regional_first_boss?([viola,bad_type]) &&
     BlueStory.regional_first_boss?([ordinary_leader]), "Wrong exemption reach")
BlueStory.with_regional_full_power do
  need(!BlueStory.regional_first_boss?([viola]) &&
       effective(viola)==[[:SURSKIT,3],[:SPEWPA,3]],"Full Power must still cap the roster")
end
$PokemonGlobal.blue_regions["current"]="DECADES"
need(!BlueStory.regional_first_boss?([viola]) && !BlueCampaign.boss?(viola),"Region opt-in leaked to Decades")
$PokemonGlobal.blue_regions["current"]="KALOS"
need(!BlueKalosOpeningBattle.viola && Marshal.dump(roster)==starting_party,"Party/level or genuine false return changed")
puts "MAPID_WINDOWS_KALOS_VIOLA_AUTHORED_TEAM_CONTRACT_OK exact_type=true exact_name=true wrong_name_rejected=true wrong_type_rejected=true changed_levels=0 false_result_unchanged=true actual_stock_normalization_path=true second_story_path=true wrong_variant_rejected=true dec_non_regression=true full_power_preserved=true native=false"
