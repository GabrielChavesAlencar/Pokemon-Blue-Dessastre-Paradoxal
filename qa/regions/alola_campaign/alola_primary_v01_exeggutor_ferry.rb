# frozen_string_literal: true
require_relative "alola_primary_v01_hapu_ceremony"
module BlueAlolaV01ExeggutorFerry
  H=BlueAlolaV01HapuCeremony
  X=H::X
  L=H::L
  A=H::A
  D=BlueAlolaV01AetherDepartPoni
  FIELD=:@blue_alola_v01_exeggutor_ferry
  ACTORS={
    chief:[6009,5,[47,24],[47,25],8,"Chefe de Seafolk no S.S. Magikarp","NPC_USUM_Veteran_Man"],
    sailor:[6078,1,[50,35],[50,36],8,"Condutor do S.S. Magikarp","NPC_USUM_Veteran_Man"],
    lillie:[6078,2,[48,34],[48,35],8,"Lillie na praia de Exeggutor Island","AlolaV01LillieKanto"],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def ask(text); pbConfirmMessage(text); end
    def ready?
      H.witnessed? && D.wilds_ready? && [6009,6078].all? { |i| File.file?("Data/Map#{i}.rxdata") }
    end
    def state
      return nil unless ready?
      v=$PokemonGlobal.instance_variable_get(FIELD) || 0
      v if [0,1,2].include?(v)
    end
    def landed?; state && state>=1; end
    def briefed?; state==2; end
    def save(n); $PokemonGlobal.instance_variable_set(FIELD,n); end
    def owns?(k)
      mid,i,tile,st,face,label,art=ACTORS.fetch(k)
      e=X.actor(mid,[52,43],i,tile,st,face,"Alola V01: "+label)
      e && e.character_name==art &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01ExeggutorFerry.#{k}"],[]])
    end
    def can_board?(k)
      ready? && !$PokemonGlobal.surfing && !$game_temp.player_transferring && $scene.is_a?(Scene_Map) && owns?(k)
    end
    def chief
      @outcome=:blocked
      return unless can_board?(:chief)
      return @outcome=:declined unless ask("Ir de S.S. Magikarp para Exeggutor Island?")
      return unless can_board?(:chief)
      if defined?(BlueAlolaV01HapuGrandTrial) && BlueAlolaV01HapuGrandTrial.ready?
        BlueAlolaV01HapuGrandTrial.reveal
        say("Chefe: Hapu espera junto ao pedestal. A balsa vai levar você de volta à ilha.")
      else
        say("Chefe: A flauta está no alto da ilha. O S.S. Magikarp vai levar vocês até lá.")
      end
      save(1) unless landed?
      D.transfer(6078,50,36,8)
      @outcome=:boarded
    end
    def sailor
      @outcome=:blocked
      return unless landed? && can_board?(:sailor)
      return @outcome=:declined unless ask("Voltar de S.S. Magikarp para Seafolk Village?")
      return unless landed? && can_board?(:sailor)
      D.transfer(6009,48,24,4)
      @outcome=:returned
    end
    def lillie
      @outcome=:blocked
      return unless landed? && owns?(:lillie)
      return @outcome=:already_briefed if briefed?
      say("Lillie: Os Exeggutor parecem inquietos. Vamos ver o que está acontecendo antes de subir.")
      save(2)
      @outcome=:briefed
    end
  end
end
