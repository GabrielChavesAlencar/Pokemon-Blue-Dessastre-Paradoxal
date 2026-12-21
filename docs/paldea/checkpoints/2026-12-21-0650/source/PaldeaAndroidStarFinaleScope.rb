# Optional Starfall finale. Requires the full Star and exact-duel providers
# already loaded once by the chosen profile before attachments are prepared.
module PaldeaAndroidStarFinaleScope
  MESAGOZA=8002
  BY_NAME={"Clavell"=>[:clavell,19,47,26].freeze,
           "Penny"=>[:penny,20,57,25].freeze}.freeze
  FINALE_ROWS=[
    [:clavell,nil,8002,19,[47,26].freeze,"Paldea: Starfall clavell [QA]".freeze].freeze,
    [:penny,nil,8002,20,[57,25].freeze,"Paldea: Starfall penny [QA]".freeze].freeze,
    [:office,nil,8031,15,[17,37].freeze,"Paldea: Starfall office [QA]".freeze].freeze,
    [:thanks,nil,8002,21,[47,40].freeze,"Paldea: Starfall thanks [QA]".freeze].freeze
  ].freeze
  CREWS={8058=>:MAPID_STAR_GIACOMO,8059=>:MAPID_STAR_MELA,
         8060=>:MAPID_STAR_ATTICUS,8061=>:MAPID_STAR_ORTEGA,8062=>:MAPID_STAR_ERI}.freeze
  FRONT_CAMP=[8018,8021,8025,8026,8038,8058,8059,8060,8061,8062].freeze

  def self.prepare!(ending:, ready:, admit:, approved_copy:)
    return nil unless approved_copy.equal?(true) && !@bound && ready.respond_to?(:call) && admit.respond_to?(:call) &&
      ending.is_a?(Hash) && defined?(PaldeaStarfall) && defined?(PaldeaKofuExactDuel) &&
      defined?(PaldeaAndroidEndgameScope) && PaldeaStarfall.respond_to?(:bind!) &&
      PaldeaStarfall.respond_to?(:owned?) && PaldeaKofuExactDuel.respond_to?(:scope) &&
      (FRONT_CAMP - PaldeaKofuExactDuel::SEGIN_GROUPS.keys).empty?
    maps=ending[:map_rows]
    return nil unless maps.is_a?(Hash) && FINALE_ROWS.all? { |_role,_,mid,id,position,label|
      event=maps.fetch(mid,{}).fetch(id,nil)
      match=event && [event.id,event.name,event.x,event.y]==[id,label,*position]
      match && !PaldeaStarfall.bound_role(mid,id,event)
    }
    @prepared={ready:ready,admit:admit}.freeze
  end

  def self.install!(ticket:, approved_copy:)
    return false unless approved_copy.equal?(true) && !@bound && @prepared && @prepared.equal?(ticket)
    PaldeaStarfall.bind!(FINALE_ROWS,append:true)
    @bound=ticket
    owner=PaldeaKofuExactDuel.singleton_class
    owner.prepend(ExactFinale) unless owner.ancestors.include?(ExactFinale)
    Object.prepend(Audio) unless Object.ancestors.include?(Audio)
    true
  rescue StandardError, ScriptError
    false
  end

  def self.finale_owner?(trainer)
    return false unless @bound && @bound[:ready].call.equal?(true) &&
      $game_map&.map_id==MESAGOZA && $game_player &&
      @bound[:admit].call(MESAGOZA).equal?(true)
    row=BY_NAME[trainer.name]
    return false unless row
    role,id,x,y=row
    identity=PaldeaIdentidadesProgramadas::FINALE.fetch(role)
    return false unless [trainer.trainer_type,trainer.name]==identity.first(2) &&
      PaldeaIdentidadesProgramadas.owned_type?(trainer.trainer_type)
    event=$game_map.events[id]
    event && [event.x,event.y]==[x,y] &&
      PaldeaStarfall.owned?(role,nil,$game_map,event,id,$game_player)
  end

  def self.category
    return nil unless @bound && @bound[:ready].call.equal?(true)
    scope=PaldeaKofuExactDuel.scope
    return nil unless scope
    mid=$game_map&.map_id
    trainer=scope.fetch(:opponent)
    return nil unless @bound[:admit].call(mid).equal?(true)
    return BY_NAME.fetch(trainer.name).first if mid==MESAGOZA && finale_owner?(trainer)
    return :star_boss if CREWS.key?(mid) && CREWS[mid]==trainer.trainer_type
    return :star_grunt if FRONT_CAMP.include?(mid) && trainer.trainer_type==:PALDEA_STARFALL_QA
    nil
  end

  module ExactFinale
    def run(map_id,trainer)
      return super unless map_id==PaldeaAndroidStarFinaleScope::MESAGOZA &&
        PaldeaAndroidStarFinaleScope::BY_NAME.key?(trainer.name)
      return nil unless PaldeaAndroidStarFinaleScope.finale_owner?(trainer) &&
        $game_temp && !$game_temp.player_transferring && !Thread.current[PaldeaKofuExactDuel::SCOPE] &&
        trainer.party && !trainer.party.empty?
      token={map:$game_map,temp:$game_temp,opponent:trainer,
             party:trainer.party.map { |mon| row(mon) },
             suppress_money:$game_temp.battle_rules["moneyGain"]==false}.freeze
      Thread.current[PaldeaKofuExactDuel::SCOPE]=token
      begin
        yield
      rescue PaldeaKofuExactDuel::WrongRoster
        pbMessage("A equipe original desta batalha da Equipe Star não pôde ser carregada.")
        nil
      ensure
        Thread.current[PaldeaKofuExactDuel::SCOPE]=nil
      end
    end
  end

  module Audio
    private
    def pbGetTrainerBattleBGM(*args,**kw)
      key=PaldeaAndroidStarFinaleScope.category
      key ? PaldeaAndroidEndgameScope.cue(key,false) : super
    end
    def pbGetTrainerBattleBGMFromType(*args,**kw)
      key=PaldeaAndroidStarFinaleScope.category
      key ? PaldeaAndroidEndgameScope.cue(key,false) : super
    end
    def pbGetTrainerVictoryBGM(*args,**kw)
      key=PaldeaAndroidStarFinaleScope.category
      key ? PaldeaAndroidEndgameScope.cue(key,true) : super
    end
  end
end
