# The BW1 hangar; the regional TM is separate from all stock items and Fly.
module BlueUnovaSkylaGym
  SKYLA=:UNOVA_QA_KANTO_SKYLA
  WORKER=:UNOVA_QA_KANTO_MISTRALTON_WORKER
  PILOT=:UNOVA_QA_KANTO_MISTRALTON_PILOT
  ITEM=:UNOVA_QA_TM_ACROBATICS
  WON="MISTRALTON_SKYLA_DEFEATED".freeze
  PAID="MISTRALTON_SKYLA_ACROBATICS_DELIVERED".freeze
  INVITED="MISTRALTON_SKYLA_GYM_INVITATION".freeze
  STAND=[10,5].freeze
  ACTORS={cliff:[8,34],brady:[19,27],ted:[32,21],chase:[25,13],arnold:[12,6]}.freeze
  LAUNCH={cliff:[9,31],brady:[22,24],ted:[36,19],chase:[23,12]}.freeze

  def self.flag(who); "MISTRALTON_GYM_WON_#{who.to_s.upcase}"; end
  def self.at?(mid,point)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player && [$game_player.x,$game_player.y]==point
  end
  def self.local
    state=BlueUnovaFennelCut.regional_state
    return nil unless state && BlueRegions.local_achievements(state,"UNOVA").include?("QUAKE")
    f=state.fetch("field_events")
    (f.fetch("UNOVA",[]).include?(INVITED) ? [state,f] : nil)
  end
  def self.open?
    at?(4032,[34,8]) && !local.nil?
  end
  def self.launch?(who)
    point=LAUNCH[who]
    v=local
    point && v && at?(4033,point) && $game_player.direction==8 && v[1].fetch("UNOVA",[]).include?(flag(who))
  end
  def self.team(name,type,data)
    npc=NPCTrainer.new(name,type)
    npc.party.replace(data.map do |species,level,gender,ability,item,moves|
      p=Pokemon.new(species,level)
      p.gender=gender
      p.ability=ability
      p.item=item if item
      p.moves.replace(moves.map { |move| Pokemon::Move.new(move) })
      p
    end)
    npc
  end
  def self.trainer(who)
    coords=ACTORS[who]
    v=local
    return false if @active || !coords || !v || !at?(4033,coords) || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1
    flags=v[1]
    local=flags.fetch("UNOVA",[])
    stamp=flag(who)
    prior=ACTORS.keys.take(ACTORS.keys.index(who))
    return false if local.include?(stamp) || !prior.all? { |k| local.include?(flag(k)) }
    type=[:ted,:chase].include?(who) ? PILOT : WORKER
    return false unless GameData::TrainerType.exists?(type)
    npc=team(who.to_s.capitalize,type,BlueUnovaSkylaBW1::TRAINERS.fetch(who))
    @active=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(npc)==1
      flags["UNOVA"]=local+[stamp]
      true
    ensure
      @active=false
    end
  end
  def self.leader
    v=local
    return false if @active || !v || !at?(4033,STAND) || $game_player.direction!=8 || !$bag
    state,flags=v
    marks=flags.fetch("UNOVA",[])
    reward=GameData::Item.try_get(ITEM)
    return false if marks.include?(PAID) || !reward || !reward.is_TM? || reward.move!=:ACROBATICS ||
      !ACTORS.keys.all? { |k| marks.include?(flag(k)) }
    @active=true
    begin
      badge=BlueRegions.local_achievements(state,"UNOVA").include?("JET")
      unless marks.include?(WON)
        return false if badge || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(SKYLA)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(team("Skyla",SKYLA,BlueUnovaSkylaBW1::PARTY))==1 &&
          BlueRegions.award(state,"UNOVA","JET")
        marks=marks+[WON]
        flags["UNOVA"]=marks
      else
        return false unless badge
      end
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      flags["UNOVA"]=marks+[PAID]
      pbMessage("Skyla: Leve esta máquina de Acrobatics.")
      true
    ensure
      @active=false
    end
  end
end
