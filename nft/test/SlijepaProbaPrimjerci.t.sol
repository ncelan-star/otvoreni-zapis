// SPDX-License-Identifier: MIT
pragma solidity ^0.8.28;

import {Test} from "forge-std/Test.sol";
import {SlijepaProbaPrimjerci} from "../src/SlijepaProbaPrimjerci.sol";
import {Deploy} from "../script/Deploy.s.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";
import {Base64} from "@openzeppelin/contracts/utils/Base64.sol";

contract SlijepaProbaPrimjerciTest is Test {
    SlijepaProbaPrimjerci nft;
    address owner = address(0xA11CE);
    address alice = address(0xB0B);

    function setUp() public {
        nft = new SlijepaProbaPrimjerci(owner, 100, address(0), 0);
    }

    function _contains(string memory h, string memory n) internal pure returns (bool) {
        bytes memory a = bytes(h);
        bytes memory b = bytes(n);
        if (b.length > a.length) return false;
        for (uint256 i; i <= a.length - b.length; i++) {
            bool ok = true;
            for (uint256 j; j < b.length; j++) {
                if (a[i + j] != b[j]) { ok = false; break; }
            }
            if (ok) return true;
        }
        return false;
    }

    function _json(uint256 id) internal view returns (string memory) {
        string memory uri = nft.tokenURI(id);
        string memory prefix = "data:application/json;base64,";
        assertTrue(_contains(uri, prefix));
        bytes memory u = bytes(uri);
        bytes memory b64 = new bytes(u.length - bytes(prefix).length);
        for (uint256 i; i < b64.length; i++) b64[i] = u[i + bytes(prefix).length];
        return string(_decode(b64));
    }

    // Jednostavno base64 dekodiranje za testove.
    function _decode(bytes memory d) internal pure returns (bytes memory out) {
        bytes memory t = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/";
        uint8[256] memory r;
        for (uint8 i; i < 64; i++) r[uint8(t[i])] = i;
        uint256 pad = d[d.length - 1] == "=" ? (d[d.length - 2] == "=" ? 2 : 1) : 0;
        out = new bytes(d.length / 4 * 3 - pad);
        uint256 k;
        for (uint256 i; i < d.length; i += 4) {
            uint256 v = (uint256(r[uint8(d[i])]) << 18) | (uint256(r[uint8(d[i + 1])]) << 12)
                | (uint256(r[uint8(d[i + 2])]) << 6) | uint256(r[uint8(d[i + 3])]);
            if (k < out.length) out[k++] = bytes1(uint8(v >> 16));
            if (k < out.length) out[k++] = bytes1(uint8(v >> 8));
            if (k < out.length) out[k++] = bytes1(uint8(v));
        }
    }

    function test_OnlyOwnerCanMint() public {
        vm.prank(alice);
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, alice));
        nft.mint(alice);
        vm.prank(owner);
        assertEq(nft.mint(alice), 1);
        assertEq(nft.ownerOf(1), alice);
    }

    function test_SequentialNumbering() public {
        vm.startPrank(owner);
        for (uint256 i = 1; i <= 5; i++) assertEq(nft.mint(alice), i);
        vm.stopPrank();
        assertEq(nft.totalMinted(), 5);
        vm.expectRevert();
        nft.ownerOf(6);
    }

    function test_SeriesLimit() public {
        SlijepaProbaPrimjerci small = new SlijepaProbaPrimjerci(owner, 3, address(0), 0);
        vm.startPrank(owner);
        small.mint(alice); small.mint(alice); small.mint(alice);
        vm.expectRevert(SlijepaProbaPrimjerci.SeriesFull.selector);
        small.mint(alice);
        vm.stopPrank();
        assertEq(small.MAX_SUPPLY(), 3);
    }

    function test_DefaultMaxSupplyAndZeroRejected() public {
        assertEq(nft.MAX_SUPPLY(), 100);
        vm.expectRevert(SlijepaProbaPrimjerci.InvalidMaxSupply.selector);
        new SlijepaProbaPrimjerci(owner, 0, address(0), 0);
    }

    function test_TokenURIMetadata() public {
        vm.prank(owner);
        nft.mint(alice);
        string memory j = _json(1);
        assertTrue(_contains(j, "Slijepa proba: Turing, Wittgenstein i granica testa"));
        assertTrue(_contains(j, "ar://KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U"));
        assertTrue(_contains(j, "https://arweave.net/KwOW73YHzlECgXdWLeKBxoC72Sc5IyipAfj5IFGPa0U"));
        assertTrue(_contains(j, "0712aaaaada2fc273090528b8ab9c749737d51129dfe61ceabe03f232ff9bc68"));
        assertTrue(_contains(j, "e399f3c6baa08432eb60bdc8ba68e0858001f7a8a0f7b1c7b33ecc648241f176"));
        assertTrue(_contains(j, "0009-0001-6517-5376"));
        assertTrue(_contains(j, "Primjerak 1 od 100"));
    }

    function test_SvgContainsTitleAndNumber() public {
        vm.prank(owner);
        nft.mint(alice);
        string memory s = nft.svg(1);
        assertTrue(_contains(s, "Slijepa proba"));
        assertTrue(_contains(s, "Primjerak 1 od 100"));
        assertTrue(_contains(s, "AUTORSKI PRIMJERAK"));
        assertTrue(_contains(s, unicode"Nikola Čelan"));
    }

    function test_TokenURIRevertsForUnminted() public {
        vm.expectRevert(abi.encodeWithSelector(SlijepaProbaPrimjerci.NonexistentToken.selector, 1));
        nft.tokenURI(1);
    }

    function test_RoyaltyOffByDefault() public view {
        (address r, uint256 amt) = nft.royaltyInfo(1, 10_000);
        assertEq(r, address(0));
        assertEq(amt, 0);
    }

    function test_RoyaltySetAndDisable() public {
        vm.startPrank(owner);
        nft.setRoyalty(alice, 500);
        (address r, uint256 amt) = nft.royaltyInfo(1, 10_000);
        assertEq(r, alice);
        assertEq(amt, 500);
        nft.setRoyalty(address(0), 0);
        (r, amt) = nft.royaltyInfo(1, 10_000);
        assertEq(amt, 0);
        vm.stopPrank();
    }

    function test_RoyaltyCapAndOnlyOwner() public {
        vm.prank(owner);
        vm.expectRevert(SlijepaProbaPrimjerci.RoyaltyTooHigh.selector);
        nft.setRoyalty(alice, 1001);
        vm.prank(alice);
        vm.expectRevert(abi.encodeWithSelector(Ownable.OwnableUnauthorizedAccount.selector, alice));
        nft.setRoyalty(alice, 100);
        vm.expectRevert(SlijepaProbaPrimjerci.RoyaltyTooHigh.selector);
        new SlijepaProbaPrimjerci(owner, 100, alice, 1001);
        SlijepaProbaPrimjerci withR = new SlijepaProbaPrimjerci(owner, 100, alice, 1000);
        (, uint256 amt) = withR.royaltyInfo(1, 10_000);
        assertEq(amt, 1000);
    }

    function test_SupportsInterfaces() public view {
        assertTrue(nft.supportsInterface(0x01ffc9a7)); // ERC-165
        assertTrue(nft.supportsInterface(0x80ac58cd)); // ERC-721
        assertTrue(nft.supportsInterface(0x5b5e139f)); // ERC-721 Metadata
        assertTrue(nft.supportsInterface(0x2a55205a)); // ERC-2981
        assertFalse(nft.supportsInterface(0xffffffff));
    }

    function test_DeployChainGuard() public {
        Deploy d = new Deploy();
        d.checkChain(31337);
        d.checkChain(84532);
        vm.expectRevert(abi.encodeWithSelector(Deploy.UnsupportedChain.selector, 1));
        d.checkChain(1);
        vm.expectRevert(abi.encodeWithSelector(Deploy.UnsupportedChain.selector, 8453));
        d.checkChain(8453);
    }
}
