# Unit-level negative classifier fixture; native compilation and play are separate.
load ARGV.fetch(0)
Pokemon=Struct.new(:species,:level)
Trainer=Struct.new(:trainer_type,:name,:party)
def need(value,name)
  raise name unless value
end
module BlueCampaign
  def self.boss?(trainer) = trainer && trainer.trainer_type==:OTHER_BOSS
end
module BlueKalosOpeningBattle
  def self.viola = false
end
roster=[Pokemon.new(:SURSKIT,10),Pokemon.new(:VIVILLON,12)]
viola=Trainer.new(:BLUE_KALOS_VIOLA,"Viola",roster)
bad_name=Trainer.new(:BLUE_KALOS_VIOLA,"Not Viola",roster)
bad_type=Trainer.new(:REGIONAL_STANDARD,"Viola",roster)
near_type=Trainer.new("BLUE_KALOS_VIOLA","Viola",roster)
other_boss=Trainer.new(:OTHER_BOSS,"Unrelated",roster)
starting_party=Marshal.dump(roster)
need(BlueKalosViolaAuthoredTeam.install!,"Fixture hook didn't install")
need(BlueCampaign.boss?(viola),"Exact Viola was not recognized")
need(!BlueCampaign.boss?(bad_name),"Wrong trainer name")
need(!BlueCampaign.boss?(bad_type) && !BlueCampaign.boss?(near_type),"Wrong trainer type")
need(BlueCampaign.boss?(other_boss),"Existing boss behavior changed")
need(!BlueKalosOpeningBattle.viola && Marshal.dump(roster)==starting_party,"Party/level or genuine false return changed")
puts "MAPID_WINDOWS_KALOS_VIOLA_AUTHORED_TEAM_CONTRACT_OK exact_type=true exact_name=true wrong_name_rejected=true wrong_type_rejected=true changed_levels=0 false_result_unchanged=true native=false"
