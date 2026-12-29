# encoding: UTF-8
# Isolated front-only art. Never edits TrainerType, event graphics, roster or battle flags.
module MapIDGalarBattlePortraits
 extend self
 ASSETS={"Hop"=>["Graphics/Trainers/MapID_GalarBattle_Hop.png","00dac15f934fc98e9409727343b0421908c4a2b2a5c16ce0231c68b5661c5da7"].freeze,"Bea"=>["Graphics/Trainers/MapID_GalarBattle_Bea.png","12c1f41ce5d9e477b477cb428a5f4229d54f65ed37eeb07aa08a3863208e7045"].freeze,"Allister"=>["Graphics/Trainers/MapID_GalarBattle_Allister.png","409f419a2b82b75d5300f56bb23283d6e20333ae05ebb0c4f80ffd7b0fd238e3"].freeze,"Opal"=>["Graphics/Trainers/MapID_GalarBattle_Opal.png","564c7230bd5f031abef8fb7d465890eefe93e573b4e9e5a7bcb77477db4c2ae7"].freeze,"Gordie"=>["Graphics/Trainers/MapID_GalarBattle_Gordie.png","7d1b443fe56e19445c14b4b61b509a45d74ea00bacebc9d8841b436ceb20e8fa"].freeze,"Melony"=>["Graphics/Trainers/MapID_GalarBattle_Melony.png","7780b7b2139bc06acd4f849a7877ff2277ea11e1a28fc2667b5696a5672ed0fa"].freeze,"Raihan"=>["Graphics/Trainers/MapID_GalarBattle_Raihan.png","ef6f38e61fcf54540abd790d3bc411dad5a9ac73164c103ddc4eb19dc50d135a"].freeze,"Sordward"=>["Graphics/Trainers/MapID_GalarBattle_Sordward.png","69047bbb07e25c5cde04b086ec32c9b24bf9e0753e30f38118572dfcebe50176"].freeze,"Shielbert"=>["Graphics/Trainers/MapID_GalarBattle_Shielbert.png","98a4c6f64c86be53dbdf0aad7307f2eedbe9238627f8cf0782b031cfd5be5090"].freeze}.freeze
 def ready?;@ready==true;end
 def owner?(trainer)
  return false unless trainer && defined?($game_map) && $game_map && $game_map.map_id.between?(7000,7199)
  return false unless defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym.context?
  [defined?(MapIDGalarFirstGym) && MapIDGalarFirstGym,
   defined?(MapIDGalarSecondGym) && MapIDGalarSecondGym,
   defined?(MapIDGalarThirdGym) && MapIDGalarThirdGym,
   defined?(MapIDGalarFourthGym) && MapIDGalarFourthGym,
   defined?(MapIDGalarFifthGym) && MapIDGalarFifthGym,
   defined?(MapIDGalarPendingStory) && MapIDGalarPendingStory].any?{|m|m && m.respond_to?(:owns_trainer?) && m.owns_trainer?(trainer)} ||
   (defined?(MapIDGalarSixthEighthGyms) && defined?(MapIDGalarFifthGym) && MapIDGalarFifthGym.context? && trainer.instance_variable_get(:@mapid_galar_campaign_6_8)==true)
 end
 def finale_owner_slot?(battle,index)
  return false unless defined?(MapIDGalarFinaleIdentity) && MapIDGalarFinaleIdentity.ready? && defined?(MapIDGalarFinaleMount) && MapIDGalarFinaleMount.mounted? && defined?($game_map) && $game_map && $game_map.map_id.between?(7000,7199) && MapIDGalarFirstGym.context?
  host=MapIDGalarFinaleMount.instance_variable_get(:@host)
  return false unless host && $player && host.owner_id==$player.id && host.region_key=="GALAR"
  s=MapIDGalarFinaleIdentity.scope
  return false unless s && s[:token] && s[:map]==$game_map.map_id && s[:role].is_a?(Symbol)
  originals=Array(s[:opponents]);foes=battle.opponent
  return false unless foes.is_a?(Array)&&foes.length==originals.length&&index>=0&&index<foes.length&&s[:names]==originals.map(&:name)
  tag=MapIDGalarFinaleIdentity::TAG;sig=MapIDGalarFinaleIdentity::SIG
  foes.zip(originals).all? do |t,src|
   key=src.instance_variable_get(tag);signature=src.instance_variable_get(sig)
   next false unless key.is_a?(String)&&signature.is_a?(Array)&&MapIDGalarFinaleIdentity.owns?(t)&&t.instance_variable_get(tag)==key&&t.instance_variable_get(sig)==signature&&t.name==src.name&&t.trainer_type==src.trainer_type&&t.id==src.id&&t.respond_to?(:version)&&src.respond_to?(:version)&&t.version==src.version
   next false unless t.party.size==src.party.size&&t.party.map(&:personalID)==src.party.map(&:personalID)
   t.party.map{|pk|MapIDGalarFinaleIdentity.sig(pk)}==signature&&src.party.map{|pk|MapIDGalarFinaleIdentity.sig(pk)}==signature
  end
 end
 def path_for(battle,index,type,count)
  return nil unless ready? && battle && battle.trainerBattle? && index.is_a?(Integer) && index>=0
  foes=battle.opponent
  return nil unless foes.is_a?(Array) && foes.length==count && index<foes.length
  t=foes[index]
  return nil unless t && t.trainer_type==type && ASSETS.key?(t.name) && (owner?(t)||finale_owner_slot?(battle,index))
  path=ASSETS[t.name][0]
  return nil unless File.file?(path)
  path
 end
 module SceneFrontOnly
  def pbCreateTrainerFrontSprite(idxTrainer,trainerType,numTrainers=1)
   old=@mapid_galar_portrait_front_scope
   path=MapIDGalarBattlePortraits.path_for(@battle,idxTrainer,trainerType,numTrainers)
   @mapid_galar_portrait_front_scope=path && ["trainer_#{idxTrainer+1}",path]
   super
  ensure
   @mapid_galar_portrait_front_scope=old
  end
  def pbAddSprite(id,x,y,filename,viewport)
   scope=@mapid_galar_portrait_front_scope
   filename=scope[1] if scope && id==scope[0]
   super(id,x,y,filename,viewport)
  end
 end
 def install!
  return true if ready?
  return false unless defined?(Battle::Scene) && Battle::Scene.method_defined?(:pbCreateTrainerFrontSprite) && Battle::Scene.method_defined?(:pbAddSprite)
  return false unless defined?(MapIDGalarEncounterBridge) && ASSETS.values.all?{|path,hash|MapIDGalarEncounterBridge.validate_file(path,hash)}
  Battle::Scene.prepend(SceneFrontOnly) unless Battle::Scene.ancestors.include?(SceneFrontOnly)
  @ready=true
 end
end
