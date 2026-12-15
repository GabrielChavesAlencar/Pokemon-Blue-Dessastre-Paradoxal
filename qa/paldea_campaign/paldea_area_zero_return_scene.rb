# frozen_string_literal: true
# This local ending returns to normal play; it does not run the global
# engine's game-over/title reset or access any save files.
module PaldeaAreaZeroReturnScene
  R=PaldeaAreaZeroReturn
  F=PaldeaAreaZeroFinale
  TEXT={
    Scarlet:"Koraidon caminha ao seu lado. Por um instante, você olha para trás, na direção da cratera.",
    Violet:"Miraidon segue ao seu lado. Por um instante, você olha para trás, na direção da cratera."
  }.freeze

  def self.leave?(id,event)
    return false unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                        defined?(PaldeaOpeningCove::VERSION)
    edition=F.opening_edition($PokemonGlobal)
    accepted=R.begin_return(world:$PokemonGlobal,id:id,event:event,lab:$game_map,player:$game_player,
                            edition:edition)
    if accepted==:ready
      pbMessage("Seus amigos esperam perto da saída. Vocês decidem voltar juntos para Mesagoza.")
      return true
    end
    # Keep the exit non-blocking for a player coming back after the ending.
    accepted==:ended && F.owned?(:farewell,id,event,$game_map,$game_player)
  end

  def self.credits(id,event)
    return :locked unless $PokemonGlobal && defined?(PaldeaOpeningCovePath::A) &&
                           defined?(PaldeaOpeningCove::VERSION)
    edition=F.opening_edition($PokemonGlobal)
    R.finish(world:$PokemonGlobal,id:id,event:event,map:$game_map,player:$game_player,
             edition:edition,roll_credits: ->(selected) {
      story=TEXT[selected]
      next :retry unless story
      pbMessage(story)
      pbMessage("Nemona: Lá fora ainda tem muito para explorar. Vamos juntos na próxima?")
      pbMessage("O Caminho de Casa\nPokémon Scarlet e Violet: história original por GAME FREAK.\nAdaptação: Pokémon Blue — Desastre Paradoxal.")
      :complete
    })
  end
end
