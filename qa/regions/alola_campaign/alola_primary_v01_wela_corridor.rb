# frozen_string_literal: true
require_relative "alola_primary_v01_royal_practice"

module BlueAlolaV01WelaCorridor
  D=BlueAlolaV01RoyalDome
  R=BlueAlolaV01RoyalPractice
  X=D::X
  L=D::L
  FIELD=:@blue_alola_v01_kiawe_invitation
  RECEIPT="alola:usum:royal_example_to_wela"
  PORTS={
    into_route7:[6004,[68,43],3,[63,1],[63,2],8,"Alola V01: Royal Avenue para Rota 7",[0,6016,14,40,8,0]],
    out_route7:[6016,[44,42],1,[14,41],[14,40],2,"Alola V01: Rota 7 para Royal Avenue",[0,6004,63,2,2,0]],
    into_wela:[6016,[44,42],2,[0,32],[1,32],4,"Alola V01: Rota 7 para Wela",[0,6046,32,58,8,0]],
    out_wela:[6046,[62,62],1,[32,59],[32,58],2,"Alola V01: Wela para Rota 7",[0,6016,1,32,6,0]],
  }.freeze
  class << self
    attr_reader :outcome
    def say(text); pbMessage(text.dup); end
    def invited?; R.completed? && $PokemonGlobal.instance_variable_get(FIELD)==RECEIPT; end

    def ready?
      ids=[6004,6016,6046]
      paths=ids.map { |i| "Data/Map#{i}.rxdata" }
      return false unless paths.all? { |p| File.file?(p) }
      stamp=paths.map { |p| [File.size(p),File.mtime(p)] }
      return @ready if @stamp==stamp
      maps=ids.zip(paths.map { |p| load_data(p) }).to_h
      @ready=maps.values.map(&:tileset_id).uniq.one? && PORTS.all? { |key,(mid,size,id,xy,_,_,label,args)|
        m=maps.fetch(mid)
        e=m.events[id]
        p=e && e.pages.one? && e.pages[0]
        p && [m.width,m.height]==size && [e.name,e.x,e.y]==[label,*xy] &&
          p.trigger==0 && p.graphic.character_name.empty? && p.graphic.opacity==0 &&
          L.exact_commands?(p.list,[111,201,412,0],[[12,"BlueAlolaV01WelaCorridor.#{key}?"],args,[],[]])
      }
      @stamp=stamp
      @ready
    rescue Errno::ENOENT,NoMethodError,TypeError,ArgumentError
      false
    end

    def crossing?(key)
      return false unless invited? && ready? && !$PokemonGlobal.surfing
      *args,to=PORTS.fetch(key)
      e=X.actor(*args)
      e && e.character_name.empty? && e.opacity==0 &&
        L.exact_commands?(e.list,[111,201,412,0],[[12,"BlueAlolaV01WelaCorridor.#{key}?"],to,[],[]])
    end
    def into_route7?; crossing?(:into_route7); end
    def out_route7?; crossing?(:out_route7); end
    def into_wela?; crossing?(:into_wela); end
    def out_wela?; crossing?(:out_wela); end

    def kiawe
      @outcome=:blocked
      return unless ready? && R.completed?
      e=X.actor(6056,[28,42],6,[15,34],[15,35],8,"Alola V01: Convite de Kiawe")
      return unless e && e.character_name=="NPC_USUM_Kiawe" &&
        L.exact_commands?(e.list,[355,0],[["BlueAlolaV01WelaCorridor.kiawe"],[]])
      if invited?
        say("Kiawe: Siga pela Rota 7 até o Parque Vulcânico Wela.")
        return @outcome=:already_invited
      end
      say("Kiawe: Sou o capitão da próxima prova. Vá pela Rota 7 e suba ao Parque Vulcânico Wela.")
      $PokemonGlobal.instance_variable_set(FIELD,RECEIPT.freeze)
      @outcome=:invited
    end
  end
end
