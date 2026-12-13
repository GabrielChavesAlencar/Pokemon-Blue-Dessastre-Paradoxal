# frozen_string_literal: true
require_relative "alola_primary_v01_po_town_corridor"
module BlueAlolaV01PoTownGate
  P=BlueAlolaV01PoTownCorridor
  A=P::A
  X=P::X
  L=P::L
  INV=P::INV
  FIELD=:@blue_alola_v01_po_town_gate
  HOOK=:blue_alola_v01_po_town_guard_double
  GUARD_TEAM=[
    [:ALOLAN_USUM_SKULL_GRUNT_MAN,:PAWNIARD,36,0],
    [:ALOLAN_USUM_SKULL_GRUNT_WOMAN,:SCRAGGY,36,1],
  ].freeze
  PORTS={
    into_town:[6026,[48,38],2,[25,5],[25,6],8,"Alola V01: Portão de Po Town",[0,6008,26,41,8,0]],
    out_town:[6008,[52,43],1,[26,42],[26,41],2,"Alola V01: Po Town para Rota 17",[0,6026,25,6,2,0]],
  }.freeze
  ACTORS={
    left_guard:[4,[24,7],[24,8],8,"Recruta Pawniard no portão","NPC_USUM_Skull_Grunt_Man"],
    right_guard:[5,[26,7],[26,8],8,"Recruta Scraggy no portão","NPC_USUM_Skull_Grunt_Woman"],
    nanu:[6,[27,7],[27,8],8,"Nanu abre Po Town","NPC_USUM_Nanu"],
  }.freeze

  class << self
    attr_reader :outcome
    def active?; !!@active; end
    def say(line); pbMessage(line.dup); end
    def ask(line); pbConfirmMessage(line); end
    def state
      return nil unless P.faba_seen? && File.file?("Data/Map6008.rxdata")
      n=$PokemonGlobal.instance_variable_get(FIELD)
      n=0 if n.nil?
      n if (0..2).include?(n)
    end
    def update(s); $PokemonGlobal.instance_variable_set(FIELD,s); end
    def open?; state==2; end
    def port?(key)
      return false unless open? && !$PokemonGlobal.surfing
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.opacity==0 && e.character_name.empty? &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01PoTownGate.#{key}?"],to,[],[]])
    end
    def into_town?; port?(:into_town); end
    def out_town?; port?(:out_town); end
    def live?(key)
      m=$game_map
      return false unless m && m.map_id==6026 && [m.width,m.height]==[48,38]
      i,xy,_,_,name,sprite=ACTORS.fetch(key)
      e=m.events[i]
      e && [e.x,e.y]==xy && e.name=="Alola V01: "+name && e.character_name==sprite &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownGate.#{key}"],[]])
    end
    def owns?(key)
      i,xy,at,d,name,*_=ACTORS.fetch(key)
      X.actor(6026,[48,38],i,xy,at,d,"Alola V01: "+name) && live?(key)
    end
    def guard_double(key)
      armed=false
      return :blocked unless state==0 && owns?(key) && live?(:left_guard) && live?(:right_guard)
      if $player.able_party.length<2
        say("Recruta: Venha com pelo menos dois Pokémon para batalhar contra nós.")
        return :needs_pair
      end
      return :unavailable if active? || $DEBUG || $PokemonGlobal.partner ||
        !$game_temp.battle_rules.empty? || BattleCreationHelperMethods.skip_battle?
      return :missing_catalog unless GUARD_TEAM.all? { |t,p,_,_| GameData::TrainerType.exists?(t) && GameData::Species.exists?(p) }
      return :declined unless ask("Batalhar contra os dois guardas da Team Skull?")
      team=GUARD_TEAM.map do |type,sp,level,gender|
        npc=NPCTrainer.new("Recruta",type,0)
        pk=Pokemon.new(sp,level)
        pk.gender=gender
        npc.party=[pk]
        npc.lose_text="O portão é seu, por enquanto."
        npc
      end
      @active=armed=true
      witness=nil
      EventHandlers.add(:on_end_battle,HOOK,proc { |d,can_lose| witness=[d,can_lose] })
      setBattleRule("double","canlose","cannotrun","outcomevar",-1)
      d=TrainerBattle.start_core(*team)
      A.need(witness==[d,true] && state==0 && owns?(key),"Po Town double-battle lost its true checkpoint")
      return :retry if d==2
      A.need(d==1,"Po Town guards were not defeated in battle")
      update(1)
      [4,5].each { |id| $game_self_switches[[6026,id,"A"]]=true }
      $game_self_switches[[6026,6,"B"]]=true
      $game_map.need_refresh=true
      say("Os dois recrutas se afastam. Um policial se aproxima do portão.")
      :won
    ensure
      if armed
        EventHandlers.remove(:on_end_battle,HOOK)
        $game_temp.clear_battle_rules
        @active=false
      end
    end
    def left_guard; @outcome=guard_double(:left_guard); end
    def right_guard; @outcome=guard_double(:right_guard); end
    def nanu
      @outcome=:blocked
      return unless state && state>=1 && owns?(:nanu)
      return @outcome=:already_open if open?
      say("Nanu: O garoto quer o Yungoos de volta, é? Posso abrir o portão, mas tome cuidado lá dentro.")
      update(2)
      @outcome=:opened
    end
    def shady
      @outcome=:blocked
      return unless open?
      e=X.actor(6008,[52,43],2,[26,9],[26,10],8,"Alola V01: Porta de Shady House")
      return unless e && L.exact_commands?(e.list,[355,0],[["BlueAlolaV01PoTownGate.shady"],[]])
      say("A entrada da Shady House está fechada.")
      @outcome=:sealed
    end
  end
end
