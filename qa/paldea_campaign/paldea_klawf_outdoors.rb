# The same Titan is shown at only one of its two authored positions.
module PaldeaKlawfOutdoors
  K=PaldeaKlawfTrial
  N=PaldeaKlawfNative
  STANDS={cliff:[33,15].freeze,chase:[41,17].freeze}.freeze

  def self.active?(global,phase)
    K::H.briefed?(global) && K.stage(global)==K::PHASES[phase]
  end

  def self.update_map(map)
    return unless map && map.map_id==K::MAP && $PokemonGlobal
    map.events.each_value do |event|
      phase=K::LABELS.key(event.name)
      next unless STANDS.key?(phase)
      visible=active?($PokemonGlobal,phase)
      event.transparent=!visible
      event.through=!visible
    end
  end

  def self.on_event(id,event,phase)
    return unless STANDS.key?(phase) && $game_map&.map_id==K::MAP && K::F.owner?($game_map,event,id,K::LABELS[phase]) &&
                  [$game_player.x,$game_player.y]==STANDS[phase] &&
                  active?($PokemonGlobal,phase)
    if phase==:cliff
      pbMessage("O Klawf Titã desce da encosta e bloqueia o caminho!")
    else
      pbMessage("Arven: Ele ficou mais forte! Meu Shellder vai lutar ao seu lado.")
    end
    result=K.on_step(global:$PokemonGlobal,map:$game_map,event:event,id:id,step:phase,battle:N.method(:battle),
         feed:->(*) { false },reset:-> { $player.heal_party },edition:N.edition($PokemonGlobal))
    case result
    when :pursuit
      pbMessage("Klawf escapou em direção à entrada rochosa.")
    when :herba_room
      pbMessage("Arven: Vencemos! O caminho para a erva ainda está sendo verificado nesta prévia.")
    when :lost_retry
      pbMessage("Arven: Recupere o fôlego. Podemos tentar de novo.")
    end
    update_map($game_map)
  end

  module Refresh
    def initialize(*args,&blk)
      PaldeaKlawfOutdoors.update_map(args[0]) if args[0].respond_to?(:events)
      super
      PaldeaKlawfOutdoors.update_map(@map) if defined?(@map)
    end
  end
end

Spriteset_Map.prepend(PaldeaKlawfOutdoors::Refresh) unless Spriteset_Map.ancestors.include?(PaldeaKlawfOutdoors::Refresh)
