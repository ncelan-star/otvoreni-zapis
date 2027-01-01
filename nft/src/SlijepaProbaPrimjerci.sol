// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {ERC721} from "@openzeppelin/contracts/token/ERC721/ERC721.sol";
import {ERC2981} from "@openzeppelin/contracts/token/common/ERC2981.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Strings} from "@openzeppelin/contracts/utils/Strings.sol";
import {Base64} from "@openzeppelin/contracts/utils/Base64.sol";

/// @title Autorski primjerci eseja „Slijepa proba: Turing, Wittgenstein i granica testa”
/// @notice Ograničena serija numeriranih primjeraka. Metapodaci i SVG slika generiraju se na lancu.
contract SlijepaProbaPrimjerci is ERC721, ERC2981, Ownable {
    using Strings for uint256;

    string public constant TITLE = "Slijepa proba: Turing, Wittgenstein i granica testa";
    string public constant AUTHOR = unicode"Nikola Čelan";
    string public constant ORCID = "https://orcid.org/0009-0001-6517-5376";
    string public constant ARWEAVE_URI = "ar://KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U";
    string public constant ARWEAVE_GATEWAY = "https://arweave.net/KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U";
    string public constant SHA256_MD = "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68";
    string public constant SHA256_PDF = "e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176";

    /// @notice Gornja granica tantijema: 10 % (1000 baznih bodova).
    uint96 public constant MAX_ROYALTY_BPS = 1000;

    uint256 public immutable MAX_SUPPLY;
    uint256 public totalMinted;

    error SeriesFull();
    error InvalidMaxSupply();
    error RoyaltyTooHigh();
    error NonexistentToken(uint256 tokenId);

    constructor(address owner_, uint256 maxSupply_, address royaltyReceiver_, uint96 royaltyBps_)
        ERC721("Slijepa proba - autorski primjerak", "SLPR")
        Ownable(owner_)
    {
        if (maxSupply_ == 0) revert InvalidMaxSupply();
        MAX_SUPPLY = maxSupply_;
        if (royaltyBps_ > 0) _setRoyalty(royaltyReceiver_, royaltyBps_);
    }

    /// @notice Izdaje sljedeći primjerak po redu (1..MAX_SUPPLY). Samo vlasnik.
    function mint(address to) external onlyOwner returns (uint256 tokenId) {
        if (totalMinted >= MAX_SUPPLY) revert SeriesFull();
        tokenId = ++totalMinted;
        _safeMint(to, tokenId);
    }

    /// @notice Postavlja ili mijenja tantijeme; bps = 0 ih isključuje.
    function setRoyalty(address receiver, uint96 bps) external onlyOwner {
        if (bps == 0) _deleteDefaultRoyalty();
        else _setRoyalty(receiver, bps);
    }

    function _setRoyalty(address receiver, uint96 bps) internal {
        if (bps > MAX_ROYALTY_BPS) revert RoyaltyTooHigh();
        _setDefaultRoyalty(receiver, bps);
    }

    function tokenURI(uint256 tokenId) public view override returns (string memory) {
        if (_ownerOf(tokenId) == address(0)) revert NonexistentToken(tokenId);
        string memory n = tokenId.toString();
        string memory m = MAX_SUPPLY.toString();
        string memory head = string.concat(
            '{"name":"', TITLE, " - Primjerak ", n, '",',
            '"description":"Autorski primjerak ', n, " od ", m, " eseja ", TITLE, ". Arhivirani zapis: ", ARWEAVE_URI, '",',
            '"image":"data:image/svg+xml;base64,', Base64.encode(bytes(svg(tokenId))), '",'
        );
        string memory json = string.concat(head, _record(), '"edition":"Primjerak ', n, " od ", m, '",', _attributes(n, m), "}");
        return string.concat("data:application/json;base64,", Base64.encode(bytes(json)));
    }

    function _record() internal pure returns (string memory) {
        return string.concat(
            '"external_url":"', ARWEAVE_GATEWAY, '",',
            '"title":"', TITLE, '","author":"', AUTHOR, '","orcid":"', ORCID, '",',
            '"arweave":"', ARWEAVE_URI, '","arweave_gateway":"', ARWEAVE_GATEWAY, '",',
            '"sha256_markdown":"', SHA256_MD, '","sha256_pdf":"', SHA256_PDF, '",'
        );
    }

    function _attributes(string memory n, string memory m) internal pure returns (string memory) {
        return string.concat(
            '"attributes":[{"trait_type":"Primjerak","value":', n, ',"max_value":', m, "},",
            '{"trait_type":"Autor","value":"', AUTHOR, '"},',
            '{"trait_type":"Vrsta","value":"Autorski primjerak"}]'
        );
    }

    function svg(uint256 tokenId) public view returns (string memory) {
        return string.concat(
            '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 600 800" width="600" height="800">',
            '<rect width="600" height="800" fill="#f5f1e8"/><rect x="30" y="30" width="540" height="740" fill="none" stroke="#1a1a1a" stroke-width="2"/>',
            '<g font-family="Georgia,serif" fill="#1a1a1a" text-anchor="middle">',
            '<text x="300" y="250" font-size="44">Slijepa proba</text>',
            '<text x="300" y="300" font-size="22">Turing, Wittgenstein i granica testa</text>',
            '<text x="300" y="380" font-size="24">', AUTHOR, "</text>",
            '<text x="300" y="560" font-size="30">Primjerak ', tokenId.toString(), " od ", MAX_SUPPLY.toString(), "</text>",
            '<text x="300" y="610" font-size="18" letter-spacing="3">AUTORSKI PRIMJERAK</text>',
            '<text x="300" y="730" font-size="11" font-family="monospace">SHA-256 MD ', SHA256_MD, "</text>",
            "</g></svg>"
        );
    }

    function supportsInterface(bytes4 id) public view override(ERC721, ERC2981) returns (bool) {
        return super.supportsInterface(id);
    }
}
