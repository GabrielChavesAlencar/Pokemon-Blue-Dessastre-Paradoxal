# BW1 Brycen: local opt-in after reaching Icirrus and the authored ice switch.
module BlueUnovaBrycenGym
  LEADER=:UNOVA_QA_KANTO_BRYCEN
  BELT=:UNOVA_QA_KANTO_ICIRRUS_BELT
  GIRL=:UNOVA_QA_KANTO_ICIRRUS_GIRL
  ITEM=:UNOVA_QA_TM_FROSTBREATH
  WON="ICIRRUS_BRYCEN_DEFEATED".freeze
  PAID="ICIRRUS_BRYCEN_FROST_BREATH_DELIVERED".freeze
  STAND=[25,6].freeze
  ACTORS={grant:[9,32],miriam:[7,19],kendrew:[26,20],mikiko:[24,14],chandra:[28,8],thomas:[22,7]}.freeze

  def self.at?(mid,point)
    !$DEBUG && $game_map && $game_map.map_id==mid && $game_player &&
      [$game_player.x,$game_player.y]==point
  end
  def self.local
    s=BlueUnovaFennelCut.regional_state
    return nil unless s && BlueRegions.local_achievements(s,"UNOVA").include?("JET")
    f=s.fetch("field_events")
    [s,f] if f.fetch("UNOVA",[]).include?("ICIRRUS_ARRIVED_FROM_TWIST")
  end
  def self.open?
    at?(4024,[22,5]) && !local.nil?
  end
  def self.mark(who); "ICIRRUS_GYM_#{who.to_s.upcase}_DEFEATED"; end
  def self.build(who,type,rows)
    t=NPCTrainer.new(who,type)
    t.party.replace(rows.map do |species,level,gender,ability,item,moves|
      m=Pokemon.new(species,level)
      m.gender=gender unless gender==2
      m.ability=ability
      m.item=item if item
      m.moves.replace(moves.map { |id| Pokemon::Move.new(id) })
      m
    end)
    t
  end
  def self.trainer(who)
    area=ACTORS[who]
    region=local
    return false if @active || !area || !region || !at?(4025,area) || $game_player.direction!=8 ||
      !$player || $player.able_pokemon_count<1
    flags=region[1]
    marks=flags.fetch("UNOVA",[])
    previous=ACTORS.keys.take(ACTORS.keys.index(who))
    return false if marks.include?(mark(who)) || !previous.all? { |k| marks.include?(mark(k)) }
    type=[:grant,:kendrew,:thomas].include?(who) ? BELT : GIRL
    return false unless GameData::TrainerType.exists?(type)
    npc=build(who.to_s.capitalize,type,BlueUnovaBrycenBW1::TRAINERS.fetch(who))
    @active=true
    begin
      setBattleRule("single","canlose","nomoney")
      return false unless TrainerBattle.start_core(npc)==1
      flags["UNOVA"]=marks+[mark(who)]
      true
    ensure
      @active=false
    end
  end
  def self.leader
    region=local
    return false if @active || !region || !at?(4025,STAND) || $game_player.direction!=8 || !$bag
    state,events=region
    marks=events.fetch("UNOVA",[])
    item=GameData::Item.try_get(ITEM)
    return false if marks.include?(PAID) || !item || !item.is_TM? || item.move!=:FROSTBREATH ||
      !marks.include?("ICIRRUS_BRYCEN_ICE_SWITCH") || !ACTORS.keys.all? { |who| marks.include?(mark(who)) }
    @active=true
    begin
      has=BlueRegions.local_achievements(state,"UNOVA").include?("FREEZE")
      unless marks.include?(WON)
        return false if has || !$player || $player.able_pokemon_count<1 || !GameData::TrainerType.exists?(LEADER)
        setBattleRule("single","canlose","nomoney")
        return false unless TrainerBattle.start_core(build("Brycen",LEADER,BlueUnovaBrycenBW1::PARTY))==1 &&
          BlueRegions.award(state,"UNOVA","FREEZE")
        marks=marks+[WON]
        events["UNOVA"]=marks
      else
        return false unless has
      end
      return false unless $bag.quantity(ITEM)>0 || $bag.add_all(ITEM,1)
      events["UNOVA"]=marks+[PAID]
      pbMessage("Brycen: Esta é a sua máquina de Frost Breath.")
      true
    ensure
      @active=false
    end
  end
end
